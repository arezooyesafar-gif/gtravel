(() => {
    const hero = document.querySelector('.nowruz-hero--orbit');
    const showAll = hero?.querySelector('[data-nowruz-show-all]');
    const results = document.querySelector('[data-nowruz-tours]');
    const filters = [...document.querySelectorAll('input[name="country-checkbox"]')];
    showAll?.addEventListener('click', event => {
        if (typeof requestDestinationTourResults !== 'function' || !window.jQuery ||
            event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        hero.querySelector('[data-nowruz-gallery-country][aria-pressed="true"]')?.setAttribute('aria-pressed', 'false');
        const sidebar = document.getElementById('sidebar');
        sidebar.querySelectorAll('input[type="checkbox"]').forEach(input => { input.checked = false; });
        hero.dispatchEvent(new CustomEvent('nowruz:preview-scene', {detail: ''}));
        hero.dispatchEvent(new Event('nowruz:reset-gallery'));
        sidebar.querySelectorAll('[data-nowruz-city-country]').forEach(city => { city.hidden = false; });
        sidebar.querySelector('#day-Count').value = '';
        [sidebar.querySelector('#fromSlider'), sidebar.querySelector('#toSlider')].forEach(input => {
            input.value = input.defaultValue;
            input.dispatchEvent(new Event('input'));
        });
        destinationPriceFilterActive = false;
        requestDestinationTourResults(results, {
            url: '/sidebar_filter',
            data: {nowruz: 1, showAll: 1, sort: window.currentSort, direction: window.currentSortDir === -1 ? 'desc' : 'asc'},
            success() { sidebar.classList.remove('fixed_pos'); },
        }, '');
    });

    const chooser = hero?.querySelector('[data-nowruz-countries]');
    if (!chooser) return;

    const buttons = [...chooser.querySelectorAll('[data-nowruz-gallery-country]')];
    const motionPreference = matchMedia('(prefers-reduced-motion: reduce)');
    const scenes = new Map([...hero.querySelectorAll('[data-nowruz-slide]')].map(slide => {
        const image = slide.querySelector('img');
        return [slide.dataset.nowruzSlideCountry, image.dataset.nowruzThumbSrc || image.dataset.nowruzSceneSrc || image.src];
    }));
    let centered = 0;
    let touchStart;
    let suppressClickUntil = 0;
    let lastWheelStep = -Infinity;

    function displayCountries(index) {
        centered = index;
        buttons.forEach((button, position) => {
            const count = buttons.length;
            const forward = (position - centered + count) % count;
            const relative = forward > count / 2 ? forward - count : forward;
            button.hidden = Math.abs(relative) > 2;
            if (button.hidden) return;
            button.dataset.orbitSlot = relative;

            const url = scenes.get(button.dataset.nowruzGalleryCountry);
            if (!url || button.querySelector('img[data-orbit-photo]')) return;

            const photo = new Image(150, 150);
            photo.alt = '';
            photo.dataset.orbitPhoto = '';
            photo.decoding = 'async';
            photo.fetchPriority = 'low';
            photo.addEventListener('load', () => {
                button.querySelector('img:not([data-orbit-photo]), .nowruz-country__fallback')?.replaceWith(photo);
            }, {once: true});
            photo.src = url;
        });
    }

    function preview(index) {
        displayCountries(index);
        hero.dispatchEvent(new CustomEvent('nowruz:preview-scene', {
            detail: buttons[index].dataset.nowruzGalleryCountry,
        }));
    }

    function select(index) {
        const country = buttons[index].dataset.nowruzGalleryCountry;
        const selected = filters.find(input => input.dataset.ctryId === country);
        if (!selected) return;
        filters.forEach(input => { input.checked = input === selected; });
        selected.dispatchEvent(new Event('change'));
    }

    filters.forEach(input => input.addEventListener('change', () => {
        const selected = filters.filter(option => option.checked);
        const index = buttons.findIndex(button => button.dataset.nowruzGalleryCountry === selected[0]?.dataset.ctryId);
        buttons.forEach((button, position) => {
            button.setAttribute('aria-pressed', String(position === index && selected.length === 1));
        });
        if (index >= 0 && selected.length === 1) displayCountries(index);
    }));

    buttons.forEach((button, index) => {
        button.addEventListener('click', () => {
            if (performance.now() >= suppressClickUntil) select(index);
        });
    });

    function rotate(step) {
        preview((centered + step + buttons.length) % buttons.length);
    }

    hero.addEventListener('nowruz:reset-gallery', () => displayCountries(0));

    chooser.addEventListener('wheel', event => {
        if (buttons.length < 2 || event.ctrlKey || event.metaKey) return;
        const delta = Math.abs(event.deltaY) >= Math.abs(event.deltaX) ? event.deltaY : event.deltaX;
        if (!delta) return;
        event.preventDefault();
        const now = performance.now();
        if (now - lastWheelStep < 440) return;
        lastWheelStep = now;
        rotate(Math.sign(delta));
    }, {passive: false});

    chooser.addEventListener('keydown', event => {
        const step = {ArrowUp: -1, ArrowDown: 1, ArrowLeft: 1, ArrowRight: -1}[event.key];
        if (!step) return;
        event.preventDefault();
        rotate(step);
        buttons[centered].focus({preventScroll: true});
    });

    chooser.addEventListener('pointerdown', event => {
        if (event.pointerType === 'touch') touchStart = {x: event.clientX, y: event.clientY};
    });
    chooser.addEventListener('pointerup', event => {
        if (!touchStart || event.pointerType !== 'touch') return;
        const x = event.clientX - touchStart.x;
        const y = event.clientY - touchStart.y;
        touchStart = undefined;
        const distance = Math.abs(y) >= Math.abs(x) ? y : x;
        if (Math.abs(distance) < 30) return;
        suppressClickUntil = performance.now() + 350;
        rotate(Math.sign(-distance));
    });
    chooser.addEventListener('pointercancel', () => { touchStart = undefined; });

    hero.dataset.orbitReady = '';
    displayCountries(0);

    window.setInterval(() => {
        if (buttons.length < 2 || document.hidden || motionPreference.matches || filters.some(input => input.checked) ||
            chooser.matches(':hover') || hero.matches(':focus-within') || hero.getBoundingClientRect().bottom <= 0) return;
        rotate(1);
    }, 3000);
})();
