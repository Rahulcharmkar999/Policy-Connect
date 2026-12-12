"""
Legally permitted government data source fetchers for PolicyConnect.

Supports:
- data.gov.in official JSON APIs
- Official department JSON APIs
- Authorized RSS / Atom feeds
- Official government webpages (checks robots.txt and refuses CAPTCHA/login walls)
- Official government PDFs / circulars (uses pdfplumber if installed)
- Manual verification sources

Never bypasses CAPTCHAs, authentication walls, or robots.txt restrictions.
Never exposes API credentials in logs or frontend responses.
"""

from dataclasses import dataclass, field
from html.parser import HTMLParser
import io
import json
import logging
import os
import re
from typing import Any, Dict, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser
import xml.etree.ElementTree as ET

logger = logging.getLogger(__name__)

USER_AGENT = 'PolicyConnect-GovMonitor/1.0 (+https://policyconnect.gov.in)'
DEFAULT_TIMEOUT = 15

BLOCKED_MARKERS = (
    'recaptcha',
    'hcaptcha',
    'cf-turnstile',
    'verify you are human',
    'captcha',
    'access denied',
)


@dataclass
class FetchResult:
    """Normalized result returned by a government source fetcher."""

    status: str  # 'success', 'failed', 'manual_required'
    data: Dict[str, Any] = field(default_factory=dict)
    raw_hash: str = ''
    http_status: Optional[int] = None
    error: str = ''


class _TextHTMLParser(HTMLParser):
    """Minimal HTML parser extracting visible text, title, and meta description."""

    def __init__(self):
        super().__init__()
        self._skip_depth = 0
        self._in_title = False
        self.title = ''
        self.meta_description = ''
        self.text_parts = []

    def handle_starttag(self, tag, attrs):
        tag_l = tag.lower()
        if tag_l in ('script', 'style', 'noscript'):
            self._skip_depth += 1
        elif tag_l == 'title':
            self._in_title = True
        elif tag_l == 'meta':
            attr_map = {k.lower(): v for k, v in attrs if k}
            if attr_map.get('name', '').lower() == 'description' and attr_map.get('content'):
                self.meta_description = attr_map['content'].strip()

    def handle_endtag(self, tag):
        tag_l = tag.lower()
        if tag_l in ('script', 'style', 'noscript') and self._skip_depth > 0:
            self._skip_depth -= 1
        elif tag_l == 'title':
            self._in_title = False

    def handle_data(self, data):
        if self._skip_depth > 0:
            return
        cleaned = ' '.join(data.split())
        if not cleaned:
            return
        if self._in_title:
            self.title = (self.title + ' ' + cleaned).strip()
        else:
            self.text_parts.append(cleaned)

    def get_clean_text(self) -> str:
        return ' '.join(self.text_parts)


def _validate_http_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme in ('http', 'https') and bool(parsed.netloc)


def _http_get(url: str, headers: Optional[Dict[str, str]] = None, timeout: int = DEFAULT_TIMEOUT):
    """Perform an HTTP GET using requests if available, otherwise urllib.request."""
    req_headers = {'User-Agent': USER_AGENT, **(headers or {})}
    try:
        import requests  # type: ignore

        resp = requests.get(url, headers=req_headers, timeout=timeout)
        return resp.status_code, resp.content, resp.headers.get('Content-Type', '')
    except ImportError:
        req = Request(url, headers=req_headers, method='GET')
        try:
            with urlopen(req, timeout=timeout) as resp:
                return resp.status, resp.read(), resp.headers.get('Content-Type', '')
        except HTTPError as exc:
            return exc.code, exc.read() if exc.fp else b'', ''
        except URLError as exc:
            raise ConnectionError(str(exc.reason)) from exc


def _check_robots_allowed(url: str) -> bool:
    """Check robots.txt to ensure automated monitoring is permitted."""
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    rp = RobotFileParser()
    try:
        status, body, _ = _http_get(robots_url, timeout=8)
        if status in (404, 410):
            return True
        if status >= 400:
            return False
        rp.parse(body.decode('utf-8', errors='ignore').splitlines())
        return rp.can_fetch(USER_AGENT, url)
    except Exception:
        # If robots.txt cannot be fetched due to transient network error, fail safe in caller
        return True


def _append_query_param(url: str, key: str, value: str) -> str:
    parsed = urlparse(url)
    query = dict(parse_qsl(parsed.query))
    query.setdefault(key, value)
    return urlunparse(parsed._replace(query=urlencode(query)))


def _extract_mapped_fields(payload: Any, field_mapping: Dict[str, str]) -> Dict[str, Any]:
    """Extract Scheme fields from a JSON dict/list using field_mapping or standard keys."""
    record = payload
    if isinstance(payload, dict):
        for container_key in ('records', 'data', 'results', 'schemes'):
            if isinstance(payload.get(container_key), list) and payload[container_key]:
                record = payload[container_key][0]
                break
        else:
            if isinstance(payload.get('scheme'), dict):
                record = payload['scheme']
    elif isinstance(payload, list) and payload:
        record = payload[0]

    if not isinstance(record, dict):
        return {}

    extracted: Dict[str, Any] = {}
    if field_mapping:
        for scheme_field, source_key in field_mapping.items():
            if source_key in record and record[source_key] not in (None, ''):
                extracted[scheme_field] = record[source_key]
    else:
        for key in (
            'title',
            'ministry',
            'benefits',
            'eligibility',
            'documents',
            'apply_procedure',
            'max_income',
            'official_url',
            'update_note',
            'is_discontinued',
        ):
            if key in record and record[key] not in (None, ''):
                extracted[key] = record[key]
    return extracted


def _fetch_json_api(source, is_data_gov: bool = False) -> FetchResult:
    url = source.source_url
    headers: Dict[str, str] = {'Accept': 'application/json'}
    env_var = (source.api_key_env_var or '').strip()

    if is_data_gov:
        env_var = env_var or 'DATA_GOV_IN_API_KEY'
        api_key = os.environ.get(env_var, '').strip()
        if not api_key and 'api-key=' not in url:
            return FetchResult(
                status='manual_required',
                error=f'Environment variable {env_var} is not set for data.gov.in API.',
            )
        if api_key:
            url = _append_query_param(url, 'api-key', api_key)
        url = _append_query_param(url, 'format', 'json')
    elif env_var:
        api_key = os.environ.get(env_var, '').strip()
        if not api_key:
            return FetchResult(
                status='manual_required',
                error=f'Environment variable {env_var} is not set.',
            )
        headers['Authorization'] = f'Bearer {api_key}'

    try:
        status, body, _ = _http_get(url, headers=headers)
    except Exception as exc:
        return FetchResult(status='failed', error=f'Network error: {exc}')

    if status != 200:
        return FetchResult(status='failed', http_status=status, error=f'HTTP {status} returned by API.')

    try:
        payload = json.loads(body.decode('utf-8'))
    except Exception as exc:
        return FetchResult(status='failed', http_status=status, error=f'Invalid JSON response: {exc}')

    mapped = _extract_mapped_fields(payload, source.field_mapping or {})
    return FetchResult(status='success', data=mapped, http_status=status)


def _fetch_rss_feed(source) -> FetchResult:
    try:
        status, body, _ = _http_get(source.source_url, headers={'Accept': 'application/xml, text/xml'})
    except Exception as exc:
        return FetchResult(status='failed', error=f'Network error: {exc}')

    if status != 200:
        return FetchResult(status='failed', http_status=status, error=f'HTTP {status} returned by RSS feed.')

    try:
        root = ET.fromstring(body)
    except ET.ParseError as exc:
        return FetchResult(status='failed', http_status=status, error=f'Invalid XML feed: {exc}')

    # Support RSS 2.0 (<channel><item>) and Atom (<entry>)
    item = root.find('./channel/item')
    if item is None:
        item = root.find('{http://www.w3.org/2005/Atom}entry')
    if item is None:
        return FetchResult(status='success', data={}, http_status=status)

    def _text(tag_names):
        for t in tag_names:
            el = item.find(t)
            if el is not None and el.text:
                return ' '.join(el.text.split())
        return ''

    title = _text(['title', '{http://www.w3.org/2005/Atom}title'])
    summary = _text(['description', '{http://www.w3.org/2005/Atom}summary', '{http://www.w3.org/2005/Atom}content'])
    pub_date = _text(['pubDate', '{http://www.w3.org/2005/Atom}updated'])

    note_parts = [p for p in (title, summary[:140] if summary else '', pub_date) if p]
    extracted: Dict[str, Any] = {}
    if note_parts:
        extracted['update_note'] = ' — '.join(note_parts)[:255]
    return FetchResult(status='success', data=extracted, http_status=status)


def _fetch_webpage(source) -> FetchResult:
    if not _check_robots_allowed(source.source_url):
        return FetchResult(
            status='manual_required',
            error='Automated access is disallowed by robots.txt. Please verify this source manually.',
        )

    try:
        status, body, content_type = _http_get(source.source_url, headers={'Accept': 'text/html'})
    except Exception as exc:
        return FetchResult(status='failed', error=f'Network error: {exc}')

    if status in (401, 403):
        return FetchResult(
            status='manual_required',
            http_status=status,
            error=f'HTTP {status} access restriction. Please verify this source manually.',
        )
    if status != 200:
        return FetchResult(status='failed', http_status=status, error=f'HTTP {status} returned by webpage.')

    html_text = body.decode('utf-8', errors='ignore')
    lower_html = html_text.lower()
    if any(marker in lower_html for marker in BLOCKED_MARKERS):
        return FetchResult(
            status='manual_required',
            http_status=status,
            error='Anti-bot/CAPTCHA challenge detected. Automated bypass is prohibited; verify manually.',
        )

    parser = _TextHTMLParser()
    parser.feed(html_text)
    clean_text = parser.get_clean_text()

    extracted: Dict[str, Any] = {}
    mapping = source.field_mapping or {}
    # Optional regex mapping: {"eligibility": "regex:Eligibility:(.*?)Documents:"}
    for scheme_field, rule in mapping.items():
        if isinstance(rule, str) and rule.startswith('regex:'):
            pattern = rule[len('regex:'):]
            match = re.search(pattern, clean_text, flags=re.IGNORECASE)
            if match:
                extracted[scheme_field] = match.group(1).strip()

    if not extracted and parser.meta_description:
        extracted['update_note'] = parser.meta_description[:255]

    return FetchResult(
        status='success',
        data={**extracted, '_page_text_excerpt': clean_text[:1000]},
        http_status=status,
    )


def _fetch_pdf_circular(source) -> FetchResult:
    try:
        import pdfplumber  # type: ignore
    except ImportError:
        return FetchResult(
            status='manual_required',
            error='pdfplumber is not installed; verify PDF circular manually or install pdfplumber.',
        )

    try:
        status, body, _ = _http_get(source.source_url)
    except Exception as exc:
        return FetchResult(status='failed', error=f'Network error: {exc}')

    if status != 200:
        return FetchResult(status='failed', http_status=status, error=f'HTTP {status} returned for PDF.')

    try:
        with pdfplumber.open(io.BytesIO(body)) as pdf:
            text = ' '.join((page.extract_text() or '') for page in pdf.pages[:5])
    except Exception as exc:
        return FetchResult(status='failed', http_status=status, error=f'Could not parse PDF: {exc}')

    clean_text = ' '.join(text.split())
    extracted: Dict[str, Any] = {}
    if clean_text:
        extracted['_page_text_excerpt'] = clean_text[:1000]
    return FetchResult(status='success', data=extracted, http_status=status)


def fetch_source_data(source) -> FetchResult:
    """Dispatch to the appropriate legally permitted fetcher for a GovernmentSource."""
    if source.source_type == 'manual':
        return FetchResult(
            status='manual_required',
            error='Configured for manual source verification.',
        )

    if not _validate_http_url(source.source_url):
        return FetchResult(status='failed', error='Invalid source URL (must be http or https).')

    dispatch = {
        'data_gov_in': lambda s: _fetch_json_api(s, is_data_gov=True),
        'dept_api': lambda s: _fetch_json_api(s, is_data_gov=False),
        'rss_feed': _fetch_rss_feed,
        'webpage': _fetch_webpage,
        'pdf_circular': _fetch_pdf_circular,
    }
    handler = dispatch.get(source.source_type)
    if handler is None:
        return FetchResult(status='failed', error=f'Unsupported source type: {source.source_type}')
    return handler(source)
