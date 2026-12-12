import json
import os
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase

from schemes.models import (
    Category,
    GovernmentSource,
    PortalNotification,
    Scheme,
    SchemeChange,
    SourceCheckLog,
)
from schemes.monitoring.service import (
    approve_scheme_change,
    reject_scheme_change,
    sync_source,
)


class MonitoringEngineTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin_mon', password='Password123!', is_staff=True, is_superuser=True
        )
        self.category = Category.objects.create(name='Agriculture', slug='agriculture', total_count=1)
        self.scheme = Scheme.objects.create(
            category=self.category,
            title='PM-KISAN Samman Nidhi',
            ministry='Ministry of Agriculture',
            level='Central',
            target_group='Farmer',
            max_income=500000,
            benefits='Rs 6000 per year in 3 installments.',
            eligibility='Small and marginal farmer families.',
            documents='Aadhaar Card, Bank Passbook, Land Record',
            apply_procedure='Apply via pmkisan.gov.in',
            official_url='https://pmkisan.gov.in/',
        )
        self.source = GovernmentSource.objects.create(
            scheme=self.scheme,
            name='data.gov.in PM-KISAN Feed',
            source_type='dept_api',
            source_url='https://api.example.gov.in/pmkisan',
            field_mapping={'benefits': 'benefit_text', 'eligibility': 'elig_text'},
            monitoring_enabled=True,
        )

    @patch('schemes.monitoring.fetchers._http_get')
    def test_sync_detects_change_and_prevents_duplicates(self, mock_get):
        payload = json.dumps({
            'records': [
                {
                    'benefit_text': 'Rs 8000 per year in 4 installments.',
                    'elig_text': 'Small and marginal farmer families.',
                }
            ]
        }).encode('utf-8')
        mock_get.return_value = (200, payload, 'application/json')

        res1 = sync_source(self.source, force=True)
        self.assertEqual(res1['status'], 'success')
        self.assertEqual(res1['changes_detected'], 1)
        self.assertEqual(SchemeChange.objects.count(), 1)

        change = SchemeChange.objects.first()
        self.assertEqual(change.field_name, 'benefits')
        self.assertEqual(change.status, 'pending')
        # Live scheme must NOT be modified before admin approval
        self.scheme.refresh_from_db()
        self.assertEqual(self.scheme.benefits, 'Rs 6000 per year in 3 installments.')

        # Second sync with identical payload must NOT create duplicate SchemeChange
        res2 = sync_source(self.source, force=True)
        self.assertEqual(res2['changes_detected'], 0)
        self.assertEqual(SchemeChange.objects.count(), 1)
        self.assertEqual(SourceCheckLog.objects.count(), 2)

    @patch('schemes.monitoring.fetchers._http_get')
    def test_approve_change_updates_scheme_and_notifies(self, mock_get):
        payload = json.dumps({
            'records': [
                {'benefit_text': 'Rs 8000 per year in 4 installments.'}
            ]
        }).encode('utf-8')
        mock_get.return_value = (200, payload, 'application/json')
        sync_source(self.source, force=True)

        change = SchemeChange.objects.get(field_name='benefits')
        updated_scheme = approve_scheme_change(change, self.admin, review_note='Verified from official API')

        self.assertEqual(updated_scheme.benefits, 'Rs 8000 per year in 4 installments.')
        self.assertTrue(updated_scheme.is_new_update)
        self.assertIsNotNone(updated_scheme.recently_updated_at)

        change.refresh_from_db()
        self.assertEqual(change.status, 'approved')
        self.assertEqual(change.reviewed_by, self.admin)
        self.assertEqual(PortalNotification.objects.filter(scheme=self.scheme, notif_type='scheme_update').count(), 1)

    @patch('schemes.monitoring.fetchers._http_get')
    def test_reject_change_keeps_scheme_unchanged(self, mock_get):
        payload = json.dumps({
            'records': [{'benefit_text': 'Unverified draft benefit'}]
        }).encode('utf-8')
        mock_get.return_value = (200, payload, 'application/json')
        sync_source(self.source, force=True)

        change = SchemeChange.objects.get(field_name='benefits')
        reject_scheme_change(change, self.admin, review_note='Draft notice only')

        change.refresh_from_db()
        self.assertEqual(change.status, 'rejected')
        self.scheme.refresh_from_db()
        self.assertEqual(self.scheme.benefits, 'Rs 6000 per year in 3 installments.')

    @patch('schemes.monitoring.fetchers._http_get')
    def test_temporary_failure_does_not_discontinue_scheme(self, mock_get):
        mock_get.side_effect = ConnectionError('Timeout')
        res = sync_source(self.source, force=True)
        self.assertEqual(res['status'], 'failed')
        self.scheme.refresh_from_db()
        self.assertFalse(self.scheme.is_discontinued)
        self.source.refresh_from_db()
        self.assertEqual(self.source.last_status, 'failed')

    @patch('schemes.monitoring.fetchers._http_get')
    def test_webpage_respects_robots_and_blocks_captcha(self, mock_get):
        web_source = GovernmentSource.objects.create(
            scheme=self.scheme,
            name='Official Portal Webpage',
            source_type='webpage',
            source_url='https://portal.example.gov.in/pmkisan',
        )
        # First call: robots.txt allows; second call: page has recaptcha
        mock_get.side_effect = [
            (200, b'User-agent: *\nAllow: /', 'text/plain'),
            (200, b'<html><body>Please complete reCAPTCHA</body></html>', 'text/html'),
        ]
        res = sync_source(web_source, force=True)
        self.assertEqual(res['status'], 'manual_required')

    @patch.dict(os.environ, {'DATA_GOV_IN_API_KEY': ''}, clear=False)
    def test_data_gov_missing_api_key_handled_gracefully(self):
        dg_source = GovernmentSource.objects.create(
            scheme=self.scheme,
            name='data.gov.in Resource',
            source_type='data_gov_in',
            source_url='https://api.data.gov.in/resource/12345',
            api_key_env_var='DATA_GOV_IN_API_KEY',
        )
        res = sync_source(dg_source, force=True)
        self.assertEqual(res['status'], 'manual_required')

    @patch('schemes.monitoring.fetchers._http_get')
    def test_management_command_sync_schemes(self, mock_get):
        payload = json.dumps({
            'records': [{'elig_text': 'All landholding farmer families.'}]
        }).encode('utf-8')
        mock_get.return_value = (200, payload, 'application/json')
        call_command('sync_schemes', '--force')
        self.assertEqual(SchemeChange.objects.filter(field_name='eligibility', status='pending').count(), 1)

    def test_admin_monitoring_tab_and_approval_flow(self):
        change = SchemeChange.objects.create(
            scheme=self.scheme,
            source=self.source,
            field_name='benefits',
            change_type='modified',
            previous_value=self.scheme.benefits,
            new_value='Rs 7500 per year verified.',
            source_url=self.source.source_url,
            change_hash='testhash123',
            status='pending',
        )

        self.client.force_login(self.admin)
        resp = self.client.get('/admin-dashboard/?tab=monitoring')
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Government Scheme Monitoring')
        self.assertContains(resp, 'Approve Update')

        approve_resp = self.client.post(
            '/admin-dashboard/?tab=monitoring',
            {'action': 'approve_scheme_change', 'change_id': change.id},
            follow=True,
        )
        self.assertEqual(approve_resp.status_code, 200)
        self.scheme.refresh_from_db()
        self.assertEqual(self.scheme.benefits, 'Rs 7500 per year verified.')

        hist_resp = self.client.get('/update-history/')
        self.assertEqual(hist_resp.status_code, 200)
        self.assertContains(hist_resp, 'Rs 7500 per year verified.')

        detail_resp = self.client.get(f'/scheme/{self.scheme.id}/')
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, 'Recently Updated')

        poll_resp = self.client.get('/api/updates/poll/')
        self.assertEqual(poll_resp.status_code, 200)
        self.assertTrue(poll_resp.json()['ok'])

    def test_citizen_user_cannot_access_admin_monitoring(self):
        citizen = User.objects.create_user(username='citizen1', password='Password123!')
        self.client.force_login(citizen)
        resp = self.client.get('/admin-dashboard/?tab=monitoring')
        self.assertEqual(resp.status_code, 302)
