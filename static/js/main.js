document.addEventListener("DOMContentLoaded", () => {
    let filterTimeout;
    const skinCards = document.querySelectorAll(".skin-card");
    console.log(`🔍 ${skinCards.length} cards encontrados`);

    // ================= KILL UUIDs NUCLEAR =================
    function killUUIDs() {
        skinCards.forEach((card, i) => {
            console.log(`🧹 Card ${i}:`, card.innerHTML.substring(0, 100));
            
            // 1. TreeWalker para text nodes UUID
            const walker = document.createTreeWalker(card, NodeFilter.SHOW_TEXT);
            const uuidTexts = [];
            let node;
            while (node = walker.nextNode()) {
                const text = node.textContent.trim();
                if (/[0-9a-f]{8}[- ]?[0-9a-f]{4}[- ]?[0-9a-f]{4}[- ]?[0-9a-f]{4}[- ]?[0-9a-f]{12}/i.test(text)) {
                    uuidTexts.push(node);
                }
            }
            uuidTexts.forEach(node => node.remove());
            
            // 2. Remove elementos UUID
            ['[id*="uuid"]', '[class*="uuid"]', '[data-uuid]', '[data-id*="uuid"]'].forEach(sel => {
                Array.from(card.querySelectorAll(sel)).forEach(el => el.remove());
            });
            
            // 3. Limpa spans/small com UUID
            Array.from(card.querySelectorAll('span:not(.skin-rarity-badge), small')).forEach(el => {
                if (el.textContent.match(/[0-9a-f]{8}/i)) el.remove();
            });
            
            // 4. Reconstrói HTML limpo
            const visual = card.querySelector('.skin-visual');
            const badge = card.querySelector('.skin-rarity-badge');
            const checkbox = card.querySelector('input[type="checkbox"]');
            if (visual && checkbox) {
                card.innerHTML = '';
                card.appendChild(checkbox);
                if (visual) card.appendChild(visual);
                if (badge) card.appendChild(badge);
            }
        });
        console.log('💀 UUIDs ANIQUILADOS!');
    }
    killUUIDs();

    const checkboxes = document.querySelectorAll(".skin-card input[type=checkbox]");
    const searchInput = document.getElementById("search");
    const raritySelect = document.getElementById("rarity-filter");

    function normalize(str) {
        return str?.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').trim() || '';
    }

    function filterSkins() {
        const query = normalize(searchInput?.value);
        const rarity = raritySelect?.value || '';
        let matches = 0;

        skinCards.forEach(card => {
            const name = normalize(card.dataset.name);
            const cardRarity = card.dataset.rarity || '';
            const matchName = !query || name.includes(query);
            const matchRarity = !rarity || cardRarity === rarity;
            const show = matchName && matchRarity;
            
            if (show) {
                card.style.cssText = 'display:flex !important; visibility:visible !important; height:auto !important; opacity:1 !important;';
                matches++;
            } else {
                card.style.cssText = 'display:none !important; visibility:hidden !important; height:0 !important; opacity:0 !important;';
            }
        });

        console.log(`🎯 "${searchInput?.value || ''}" + ${rarity} = ${matches}/${skinCards.length}`);
        updateCounter();
        killUUIDs(); // Re-kill após filtro
    }

    function debounceFilter() {
        clearTimeout(filterTimeout);
        filterTimeout = setTimeout(filterSkins, 200);
    }

    if (searchInput) {
        searchInput.addEventListener("input", debounceFilter);
        searchInput.addEventListener("keydown", e => e.key === 'Escape' && (searchInput.value = raritySelect.value = '') && filterSkins());
    }
    if (raritySelect) raritySelect.addEventListener("change", filterSkins);

    checkboxes.forEach(cb => cb.addEventListener("change", e => {
        e.target.closest('.skin-card').classList.toggle('selected', e.target.checked);
        updateCounter();
    }));

    function updateCounter() {
        const visible = Array.from(skinCards).filter(c => c.style.display !== 'none');
        const checked = visible.filter(c => c.querySelector('input:checked')).length;
        const btn = document.querySelector(".btn-save");
        btn.textContent = visible.length ? `💾 Salvar (${checked}/${visible.length})` : '💾 Salvar (0)';
        btn.disabled = !visible.length;
        btn.classList.toggle('has-selections', checked > 0);
    }

    document.querySelectorAll('.nav-links a').forEach(link => {
        link.style.transition = 'transform 0.3s';
        link.addEventListener('mouseenter', () => link.style.transform = 'scale(1.05)');
        link.addEventListener('mouseleave', () => link.style.transform = 'scale(1)');
    });

    filterSkins();
});
