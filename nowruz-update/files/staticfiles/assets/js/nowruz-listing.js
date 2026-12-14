(() => {
    const slider = document.querySelector('[data-nowruz-slider]');
    let chooseScene;
    if (slider) {
        const stage = slider.querySelector('[data-nowruz-stage]');
        const slides = [...slider.querySelectorAll('[data-nowruz-slide]')];
        const countryChoices = slider.querySelectorAll('[data-nowruz-country], [data-nowruz-gallery-country]');
        const viewLabel = slider.querySelector('[data-nowruz-view-label]');
        const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
        let current = 0;
        let requested = 0;
        let pointerFrame;
        let scrollFrame;

        function centerWindow() {
            cancelAnimationFrame(pointerFrame);
            stage.style.removeProperty('--nowruz-window-x');
            stage.style.removeProperty('--nowruz-window-y');
        }

        function updateCameraZoom() {
            cancelAnimationFrame(scrollFrame);
            if (slider.dataset.motion !== 'on') {
                stage.style.removeProperty('--nowruz-camera-zoom');
                return;
            }
            scrollFrame = requestAnimationFrame(() => {
                const bounds = slides[0].getBoundingClientRect();
                const depth = Math.max(0, Math.min(1, -bounds.top / bounds.height));
                stage.style.setProperty('--nowruz-camera-zoom', (1.07 + depth * .16).toFixed(4));
            });
        }

        async function prepareScene(slide) {
            const photo = slide.querySelector('[data-nowruz-scene-src]');
            if (!photo || photo.classList.contains('is-ready')) return;
            if (!photo.hasAttribute('src')) {
                const source = slide.querySelector('[data-nowruz-scene-srcset]');
                if (source) source.srcset = source.dataset.nowruzSceneSrcset;
                photo.src = photo.dataset.nowruzSceneSrc;
            }
            await photo.decode();
            photo.classList.add('is-ready');
        }

        chooseScene = async country => {
            const next = Math.max(0, slides.findIndex(slide => slide.dataset.nowruzSlideCountry === country));
            countryChoices.forEach(choice => {
                if ((choice.dataset.nowruzCountry ?? choice.dataset.nowruzGalleryCountry) === country) {
                    choice.setAttribute('aria-current', 'true');
                    viewLabel.textContent = choice.querySelector('.nowruz-country__name').textContent.trim();
                } else {
                    choice.removeAttribute('aria-current');
                }
            });
            requested = next;
            if (next === current) return;
            let ready = next;
            try {
                await prepareScene(slides[next]);
            } catch {
                ready = 0;
            }
            if (requested !== next || ready === current) return;
            slides.forEach((slide, i) => {
                slide.classList.toggle('is-leaving', !reducedMotion.matches && i === current);
                slide.classList.toggle('is-active', i === ready);
                slide.classList.toggle('is-entering', i === ready);
                slide.setAttribute('aria-hidden', String(i !== ready));
            });
            current = ready;
        };

        slider.addEventListener('nowruz:preview-scene', event => chooseScene(event.detail));

        function syncMotion() {
            const motion = !reducedMotion.matches && !document.hidden;
            slider.dataset.motion = motion ? 'on' : 'off';
            if (!motion) centerWindow();
            updateCameraZoom();
        }

        slider.addEventListener('animationend', event => {
            if (event.animationName !== 'nowruz-enter' && event.animationName !== 'nowruz-gallery-fade') return;
            slider.querySelector('.is-leaving')?.classList.remove('is-leaving');
        });
        stage.addEventListener('pointermove', event => {
            if (event.pointerType !== 'mouse' || slider.dataset.motion !== 'on') return;
            cancelAnimationFrame(pointerFrame);
            pointerFrame = requestAnimationFrame(() => {
                const bounds = slides[0].getBoundingClientRect();
                const x = Math.max(-.5, Math.min(.5, (event.clientX - bounds.left) / bounds.width - .5));
                const y = Math.max(-.5, Math.min(.5, (event.clientY - bounds.top) / bounds.height - .5));
                stage.style.setProperty('--nowruz-window-x', `${x * bounds.width * .055}px`);
                stage.style.setProperty('--nowruz-window-y', `${y * bounds.height * .045}px`);
            });
        });
        window.addEventListener('scroll', updateCameraZoom, {passive: true});
        window.addEventListener('resize', updateCameraZoom);
        stage.addEventListener('pointerleave', centerWindow);
        reducedMotion.addEventListener('change', syncMotion);
        document.addEventListener('visibilitychange', syncMotion);
        syncMotion();
    }

    const list = document.querySelector('[data-nowruz-tours]');
    if (!list) return;
    const countries = [...document.querySelectorAll('input[name="country-checkbox"]')];
    const destinationButtons = [...document.querySelectorAll('[data-nowruz-country]')];
    const cities = document.querySelectorAll('[data-nowruz-city-country]');
    const title = document.getElementById('nowruz-results');

    function updateCountries() {
        const selected = countries.filter(input => input.checked).map(input => input.dataset.ctryId);
        destinationButtons.forEach(button => {
            const id = button.dataset.nowruzCountry;
            button.setAttribute('aria-pressed', String(id ? selected.length === 1 && selected[0] === id : !selected.length));
        });
        cities.forEach(city => {
            city.hidden = !!selected.length && !selected.includes(city.dataset.nowruzCityCountry);
            if (city.hidden) city.querySelector('input').checked = false;
        });
        if (selected.length <= 1) chooseScene?.(selected[0] || '');
        SidebarFilter();
    }

    countries.forEach(input => input.addEventListener('change', updateCountries));
    destinationButtons.forEach(button => button.addEventListener('click', () => {
        countries.forEach(input => { input.checked = input.dataset.ctryId === button.dataset.nowruzCountry; });
        updateCountries();
    }));
    list.addEventListener('click', event => {
        const page = event.target.closest('.page-item[data-page]');
        if (!page || page.classList.contains('active')) return;
        SidebarFilter(false, undefined, page.dataset.page);
        title.scrollIntoView({block: 'start'});
    });
})();
