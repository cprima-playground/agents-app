/**
 * Persona tab switching
 */
(function() {
  'use strict';

  function init() {
    const tablist = document.querySelector('.role-tablist');
    if (!tablist) return;

    tablist.addEventListener('click', (e) => {
      const tab = e.target.closest('[role="tab"]');
      if (!tab) return;

      const target = tab.getAttribute('aria-controls');
      if (!target) return;

      // Update tab buttons
      tablist.querySelectorAll('[role="tab"]').forEach(t => {
        t.setAttribute('aria-selected', t === tab ? 'true' : 'false');
      });

      // Update panels
      document.querySelectorAll('.role-panel').forEach(p => {
        p.classList.toggle('active', p.id === target);
      });
    });

    // Keyboard navigation
    tablist.addEventListener('keydown', (e) => {
      if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(e.key)) {
        return;
      }

      const tabs = Array.from(tablist.querySelectorAll('[role="tab"]'));
      const currentIndex = tabs.indexOf(document.activeElement);

      if (currentIndex === -1) return;

      let nextIndex;
      switch (e.key) {
        case 'ArrowLeft':
          nextIndex = currentIndex > 0 ? currentIndex - 1 : tabs.length - 1;
          break;
        case 'ArrowRight':
          nextIndex = currentIndex < tabs.length - 1 ? currentIndex + 1 : 0;
          break;
        case 'Home':
          nextIndex = 0;
          break;
        case 'End':
          nextIndex = tabs.length - 1;
          break;
      }

      e.preventDefault();
      tabs[nextIndex].focus();
      tabs[nextIndex].click();
    });
  }

  // Initialize when DOM is ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
