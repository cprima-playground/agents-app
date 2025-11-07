/**
 * Copy-to-clipboard functionality for persona summaries
 */
(function() {
  'use strict';

  const COPY_SUCCESS_DURATION = 2000; // ms

  /**
   * Copy text to clipboard
   */
  async function copyToClipboard(text) {
    try {
      // Modern clipboard API
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(text);
        return true;
      }

      // Fallback for older browsers
      const textarea = document.createElement('textarea');
      textarea.value = text;
      textarea.style.position = 'fixed';
      textarea.style.opacity = '0';
      document.body.appendChild(textarea);
      textarea.select();

      const success = document.execCommand('copy');
      document.body.removeChild(textarea);

      return success;
    } catch (err) {
      console.error('Failed to copy:', err);
      return false;
    }
  }

  /**
   * Get text content from panel
   */
  function getPanelText(panelId) {
    const panel = document.getElementById(panelId);
    if (!panel) return '';

    // Get text content, removing button text
    const clone = panel.cloneNode(true);
    clone.querySelectorAll('.copy-btn, .persona-meta-small').forEach(el => el.remove());

    return clone.textContent.trim();
  }

  /**
   * Handle copy button click
   */
  async function handleCopyClick(button) {
    const targetId = button.getAttribute('data-copy-target');
    if (!targetId) return;

    const text = getPanelText(targetId);
    if (!text) return;

    const success = await copyToClipboard(text);

    if (success) {
      // Show success feedback
      const originalText = button.textContent;
      button.textContent = '✓ Copied!';
      button.classList.add('copied');

      setTimeout(() => {
        button.textContent = originalText;
        button.classList.remove('copied');
      }, COPY_SUCCESS_DURATION);
    } else {
      // Show error feedback
      const originalText = button.textContent;
      button.textContent = '✗ Failed';

      setTimeout(() => {
        button.textContent = originalText;
      }, COPY_SUCCESS_DURATION);
    }
  }

  /**
   * Initialize copy buttons
   */
  function init() {
    document.querySelectorAll('.copy-btn').forEach(button => {
      button.addEventListener('click', () => handleCopyClick(button));
    });
  }

  // Initialize when DOM is ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
