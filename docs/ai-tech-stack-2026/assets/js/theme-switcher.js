/**
 * Theme Switcher with localStorage persistence and prefers-color-scheme detection
 */
(function() {
  'use strict';

  const STORAGE_KEY = 'agents-pub-theme';
  const DEFAULT_THEME = 'solarized-light';

  // Available themes
  const THEMES = ['solarized-light', 'solarized-dark', 'dhl'];

  /**
   * Detect system color scheme preference
   */
  function getSystemPreference() {
    if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
      return 'solarized-dark';
    }
    return DEFAULT_THEME;
  }

  /**
   * Get saved theme from localStorage or system preference
   */
  function getSavedTheme() {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (saved && THEMES.includes(saved)) {
        return saved;
      }
    } catch (e) {
      console.warn('localStorage not available:', e);
    }
    return getSystemPreference();
  }

  /**
   * Save theme to localStorage
   */
  function saveTheme(theme) {
    try {
      localStorage.setItem(STORAGE_KEY, theme);
    } catch (e) {
      console.warn('Could not save theme:', e);
    }
  }

  /**
   * Apply theme to document
   */
  function applyTheme(theme) {
    // Remove all theme classes
    THEMES.forEach(t => {
      document.body.classList.remove(`theme-${t}`);
    });

    // Add new theme class
    document.body.classList.add(`theme-${theme}`);

    // Update active button
    document.querySelectorAll('.theme-switcher button').forEach(btn => {
      btn.classList.toggle('active', btn.dataset.theme === theme);
    });

    // Save to localStorage
    saveTheme(theme);
  }

  /**
   * Initialize theme switcher
   */
  function init() {
    // Apply saved theme on load
    const savedTheme = getSavedTheme();
    applyTheme(savedTheme);

    // Listen for button clicks
    document.querySelectorAll('.theme-switcher button').forEach(btn => {
      btn.addEventListener('click', () => {
        const theme = btn.dataset.theme;
        if (theme && THEMES.includes(theme)) {
          applyTheme(theme);
        }
      });
    });

    // Listen for system preference changes
    if (window.matchMedia) {
      const darkModeQuery = window.matchMedia('(prefers-color-scheme: dark)');
      darkModeQuery.addEventListener('change', (e) => {
        // Only auto-switch if user hasn't set a preference
        try {
          const userPreference = localStorage.getItem(STORAGE_KEY);
          if (!userPreference) {
            applyTheme(e.matches ? 'solarized-dark' : DEFAULT_THEME);
          }
        } catch (err) {
          // Ignore localStorage errors
        }
      });
    }
  }

  // Initialize when DOM is ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
