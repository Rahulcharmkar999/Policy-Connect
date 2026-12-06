/**
 * Hero Banner Slider, Popular Schemes Carousel & Category Carousel Controls
 */

function scrollPopular(direction) {
    const el = document.getElementById('popularCarousel');
    if (!el) return;
    el.scrollBy({ left: direction * 250, behavior: 'smooth' });
}

function initPopularDots() {
    const el = document.getElementById('popularCarousel');
    const dotsWrap = document.getElementById('popularDots');
    if (!el || !dotsWrap) return;
    const total = el.querySelectorAll('.popular-card').length;
    const dotCount = Math.max(3, Math.ceil(total / 2));
    dotsWrap.innerHTML = Array.from({ length: dotCount }, (_, i) =>
        `<button type="button" class="pop-dot ${i === 0 ? 'active' : ''}" onclick="jumpPopularDot(${i}, ${dotCount})" aria-label="Popular slide ${i + 1}"></button>`
    ).join('');
}

function jumpPopularDot(idx, dotCount) {
    const el = document.getElementById('popularCarousel');
    if (!el) return;
    const maxScroll = el.scrollWidth - el.clientWidth;
    const target = dotCount > 1 ? (maxScroll * idx) / (dotCount - 1) : 0;
    el.scrollTo({ left: target, behavior: 'smooth' });
}

function updatePopularDots() {
    const el = document.getElementById('popularCarousel');
    const dots = document.querySelectorAll('#popularDots .pop-dot');
    if (!el || !dots.length) return;
    const maxScroll = el.scrollWidth - el.clientWidth;
    if (maxScroll <= 0) return;
    const ratio = el.scrollLeft / maxScroll;
    const activeIdx = Math.round(ratio * (dots.length - 1));
    dots.forEach((d, i) => d.classList.toggle('active', i === activeIdx));
}

let currentHeroSlide = 0;
let heroSliderTimer = null;

function initHeroSlider() {
    const slider = document.getElementById('heroSlider');
    if (!slider) return;
    startHeroAutoplay();
    slider.addEventListener('mouseenter', () => clearInterval(heroSliderTimer));
    slider.addEventListener('mouseleave', startHeroAutoplay);
}

function startHeroAutoplay() {
    clearInterval(heroSliderTimer);
    heroSliderTimer = setInterval(() => moveHeroSlide(1), 5000);
}

function goHeroSlide(index) {
    const slides = document.querySelectorAll('#heroSlider .hero-slide');
    const dots = document.querySelectorAll('#heroSliderDots .slider-dot');
    if (!slides.length) return;
    currentHeroSlide = (index + slides.length) % slides.length;
    slides.forEach((s, i) => s.classList.toggle('active', i === currentHeroSlide));
    dots.forEach((d, i) => d.classList.toggle('active', i === currentHeroSlide));
}

function moveHeroSlide(step) {
    goHeroSlide(currentHeroSlide + step);
}

function scrollCategories(direction) {
    const el = document.getElementById('categoryCarousel');
    if (!el) return;
    el.scrollBy({ left: direction * 270, behavior: 'smooth' });
}

function initCategoryDots() {
    const el = document.getElementById('categoryCarousel');
    const dotsWrap = document.getElementById('categoryDots');
    if (!el || !dotsWrap) return;
    const total = el.querySelectorAll('.category-card').length;
    const dotCount = Math.max(3, Math.ceil(total / 2));
    dotsWrap.innerHTML = Array.from({ length: dotCount }, (_, i) =>
        `<button type="button" class="cat-dot ${i === 0 ? 'active' : ''}" onclick="jumpCategoryDot(${i}, ${dotCount})" aria-label="Slide ${i + 1}"></button>`
    ).join('');
}

function jumpCategoryDot(idx, dotCount) {
    const el = document.getElementById('categoryCarousel');
    if (!el) return;
    const maxScroll = el.scrollWidth - el.clientWidth;
    const target = dotCount > 1 ? (maxScroll * idx) / (dotCount - 1) : 0;
    el.scrollTo({ left: target, behavior: 'smooth' });
}

function updateCategoryDots() {
    const el = document.getElementById('categoryCarousel');
    const dots = document.querySelectorAll('#categoryDots .cat-dot');
    if (!el || !dots.length) return;
    const maxScroll = el.scrollWidth - el.clientWidth;
    if (maxScroll <= 0) return;
    const ratio = el.scrollLeft / maxScroll;
    const activeIdx = Math.round(ratio * (dots.length - 1));
    dots.forEach((d, i) => d.classList.toggle('active', i === activeIdx));
}
