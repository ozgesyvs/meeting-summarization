document.addEventListener('DOMContentLoaded', function () {

  // Load Lottie animation for the logo
  try {
    const logoContainer = document.getElementById('lottie-logo');
    if (logoContainer) {
      if (typeof lottie !== 'undefined') { // Check if lottie object exists
        lottie.loadAnimation({
          container: logoContainer, // the dom element that will contain the animation
          renderer: 'svg',
          loop: true,
          autoplay: true,
          path: '/static/img/sitelogo.json' // the path to the animation json
        });
      } else {
        console.warn('Lottie library not loaded, skipping logo animation.');
      }
    } else {
    }
  } catch (e) {
    console.error('Error initializing Lottie animation:', e);
  }

  // Password toggle functionality
  try {
    const loginForm = document.getElementById('formAuthentication'); // Changed variable name for clarity
    if (!loginForm) {
      console.error("Login form with ID 'formAuthentication' not found. Password toggle will not be active."); // 5. Form check
      return; 
    }
    // Selector for the clickable toggle element (span)
    const passwordToggleElement = loginForm.querySelector('.form-password-toggle .input-group-text');
    if (!passwordToggleElement) {
      console.error("Password toggle clickable element (span) not found using selector '.form-password-toggle .input-group-text'. Password toggle will not be active."); // 7. Toggle span check
      return; 
    }

    // The password input field is the previous sibling of the toggle span
    const passwordField = passwordToggleElement.previousElementSibling;
    // Ensure it's an INPUT element, as expected
    if (!passwordField || passwordField.tagName !== 'INPUT') {
      console.error("Password input field not found as previousElementSibling of toggle span, or it's not an INPUT element. Password toggle may not work correctly. Found:", passwordField); // 9. Password field check
      return; 
    }    
    // The icon element is inside the toggle span
    const icon = passwordToggleElement.querySelector('i');
    if (!icon) {
      console.warn("Icon element (<i>) not found inside password toggle span. Icon visual state will not change, but type toggle should still work."); // 11. Icon check (changed to warn)
    } else {
    }

    // Add event listener in CAPTURE phase and stop propagation
    passwordToggleElement.addEventListener('click', function (event) { 
      event.stopPropagation(); // Stop event from bubbling to other listeners or capturing downwards further
      // event.preventDefault(); // Usually not needed for a span click, but can be added if there's an unexpected default action      
      const currentType = passwordField.type; 
      
      if (currentType === 'password') {
        passwordField.type = 'text'; 
        if (icon) {
          icon.classList.remove('tabler-eye-off');
          icon.classList.add('tabler-eye');
        }
      } else {
        passwordField.type = 'password'; 
        if (icon) {
          icon.classList.remove('tabler-eye');
          icon.classList.add('tabler-eye-off');
        }
      }
    }, true); // <-- Add 'true' to use the capture phase
  } catch (e) {
    console.error('Error setting up password toggle:', e); // 20. General error in setup
  }
});
