document.addEventListener('DOMContentLoaded', function() {
    // Lottie Animation
    try {
        const animationContainer = document.getElementById('topAnimation');
        if (animationContainer && typeof lottie !== 'undefined' && animationContainer.dataset.animationPath) {
            lottie.loadAnimation({
                container: animationContainer,
                renderer: 'svg',
                loop: true,
                autoplay: true,
                path: animationContainer.dataset.animationPath
            });
            animationContainer.style.backgroundColor = 'transparent';
        } else if (typeof lottie === 'undefined') {
            console.warn('Lottie library is not loaded.');
        } else if (animationContainer && !animationContainer.dataset.animationPath) {
            console.warn('Lottie animation path data attribute not found on #topAnimation element.');
        }
    } catch(e) {
        console.error("Lottie animation error:", e);
    }

    // Password Toggle - FIXED
    const togglePasswordButtons = document.querySelectorAll('.password-toggle-btn');
    console.log('Toggle Password Buttons Found:', togglePasswordButtons.length);
    togglePasswordButtons.forEach(button => {
        button.addEventListener('click', function (e) {
            console.log('Password toggle clicked'); // Log click
            e.preventDefault(); // Prevent form submission
            const targetId = this.getAttribute('data-target');
            const passwordInput = document.getElementById(targetId);
            const icon = this.querySelector('i, svg'); // More robust selector
            
            if (passwordInput && icon) {
                if (passwordInput.type === 'password') {
                    passwordInput.type = 'text';
                    icon.classList.remove('fa-eye');
                    icon.classList.add('fa-eye-slash');
                } else {
                    passwordInput.type = 'password';
                    icon.classList.remove('fa-eye-slash');
                    icon.classList.add('fa-eye');
                }
            }
        });
    });

    // Password Strength and Criteria - FIXED
    const newPasswordInput = document.getElementById('new_password');
    const strengthMeterFill = document.getElementById('strength-meter-fill');
    const strengthText = document.getElementById('strength-text');
    const criteriaList = document.querySelectorAll('#password-criteria-list li');
    const confirmPasswordInput = document.getElementById('confirm_new_password');
    const oldPasswordInput = document.getElementById('old_password');

    console.log('newPasswordInput found:', !!newPasswordInput);
    console.log('strengthMeterFill found:', !!strengthMeterFill);
    console.log('strengthText found:', !!strengthText);

    if (newPasswordInput && strengthMeterFill && strengthText) {
        // Initialize password strength and criteria on load
        console.log('Initial call to updatePasswordStrength with value:', newPasswordInput.value || '');
        updatePasswordStrength(newPasswordInput.value || ''); // Call immediately

        newPasswordInput.addEventListener('input', function() {
            console.log('New password input event, value:', this.value); // Log input event
            updatePasswordStrength(this.value);
        });
    } else {
        console.error('One or more essential elements for password strength are missing.');
    }

    function updatePasswordStrength(password) {
        console.log('updatePasswordStrength called with password:', password); // Log function call
        
        strengthText.textContent = ''; // Clear strength text first
        let strengthClass = ''; // To hold the new strength class

        // Check criteria
        const hasLength = password.length >= 8;
        const hasUppercase = /[A-Z]/.test(password);
        const hasLowercase = /[a-z]/.test(password);
        const hasNumber = /[0-9]/.test(password);
        const hasSpecial = /[^A-Za-z0-9]/.test(password);

        console.log('Criteria checks:', { hasLength, hasUppercase, hasLowercase, hasNumber, hasSpecial }); // Log criteria
        
        // Update icons and classes
        updateCriterionStatus('length', hasLength);
        updateCriterionStatus('uppercase', hasUppercase);
        updateCriterionStatus('lowercase', hasLowercase);
        updateCriterionStatus('number', hasNumber);
        updateCriterionStatus('special', hasSpecial);
        
        // Calculate score
        let score = 0;
        if (hasLength) score++;
        if (hasUppercase) score++;
        if (hasLowercase) score++;
        if (hasNumber) score++;
        if (hasSpecial) score++;
        
        // Visualize strength
        if (password.length === 0) {
            strengthMeterFill.style.width = '0%';
            // No specific strength class when empty
        } else if (score <= 2) {
            strengthClass = 'weak';
            strengthText.textContent = 'Zayıf';
        } else if (score === 3) {
            strengthClass = 'medium';
            strengthText.textContent = 'Orta';
        } else if (score === 4) {
            strengthClass = 'strong';
            strengthText.textContent = 'Güçlü';
        } else { // score === 5
            strengthClass = 'very-strong';
            strengthText.textContent = 'Çok Güçlü';
        }

        // Set className directly to ensure only base and current strength class are applied
        strengthMeterFill.className = 'strength-meter-fill' + (strengthClass ? ' ' + strengthClass : '');
        // Width is set by CSS for weak, medium, strong, very-strong classes.
        // If password is empty, width is 0%. Otherwise, CSS handles width based on class.
        if (password.length > 0 && !strengthClass) { 
            // This case should ideally not happen if score logic is correct,
            // but as a fallback, if there's a password but no strength class (e.g. score 0 but not empty)
            // we might want a default width or color. For now, CSS handles width via classes.
        }
    }
    
    function updateCriterionStatus(criterionName, isValid) {
        const criterionLi = document.querySelector(`#password-criteria-list li[data-criterion="${criterionName}"]`);
        console.log(`updateCriterionStatus: ${criterionName}, isValid: ${isValid}, li found: ${!!criterionLi}`); // Log status update
        if (criterionLi) {
            const icon = criterionLi.querySelector('i, svg'); // More robust selector
            console.log(`Icon for ${criterionName} found with 'i, svg': ${!!icon}`); // Updated log
            
            // Remove existing icon before adding new one
            if (icon) {
                icon.remove();
            }

            // Create and prepend new icon
            const newIcon = document.createElement('i');
            newIcon.classList.add('fas'); // Base class for Font Awesome Solid icons

            if (isValid) {
                criterionLi.classList.add('valid');
                criterionLi.classList.remove('invalid');
                newIcon.classList.add('fa-check-circle');
            } else {
                criterionLi.classList.remove('valid');
                criterionLi.classList.add('invalid');
                newIcon.classList.add('fa-times-circle');
            }
            criterionLi.prepend(newIcon); // Add the new icon at the beginning of the <li>

            // If Font Awesome has an explicit function to update the DOM, call it here.
            // For example: if (typeof FontAwesome !== 'undefined') { FontAwesome.dom.i2svg({ node: criterionLi }); }
            // This depends on the version and setup of Font Awesome.
            // For now, we rely on FA auto-detecting new <i> tags if its JS is observing DOM changes.

        } else {
            console.warn(`Criterion <li> element not found for: ${criterionName}`);
        }
    }

    // Add focus effects for inputs
    const inputs = document.querySelectorAll('.form-control');
    inputs.forEach(input => {
        const inputWrapper = input.closest('.input-wrapper');
        input.addEventListener('focus', function() {
            if(inputWrapper) inputWrapper.classList.add('input-focused');
        });
        input.addEventListener('blur', function() {
            if(inputWrapper) inputWrapper.classList.remove('input-focused');
        });
    });

    // Add password match validation
    if (confirmPasswordInput && newPasswordInput) {
        const validateMatch = () => {
            validatePasswordMatch(newPasswordInput.value, confirmPasswordInput.value, confirmPasswordInput);
        };
        confirmPasswordInput.addEventListener('input', validateMatch);
        newPasswordInput.addEventListener('input', () => {
            if (confirmPasswordInput.value) {
                validateMatch();
            }
        });
    }

    // Form submission with enhanced validation
    const form = document.getElementById('changePasswordForm');
    const formCard = document.querySelector('.change-password-card');

    if (form && formCard) {
        form.addEventListener('submit', function(e) {
            let isValid = true;
            clearAllErrors(form);

            // Validate current password
            if (oldPasswordInput && oldPasswordInput.value.trim() === '') {
                isValid = false;
                showError(oldPasswordInput, 'Mevcut şifre gereklidir.');
            }

            // Validate new password
            if (newPasswordInput) {
                if (newPasswordInput.value.trim() === '') {
                    isValid = false;
                    showError(newPasswordInput, 'Yeni şifre gereklidir.');
                } else {
                    const password = newPasswordInput.value;
                    const criteriaChecks = {
                        length: password.length >= 8,
                        uppercase: /[A-Z]/.test(password),
                        lowercase: /[a-z]/.test(password),
                        number: /[0-9]/.test(password),
                        special: /[^A-Za-z0-9]/.test(password)
                    };
                    if (!criteriaChecks.length) { showError(newPasswordInput, 'Şifre en az 8 karakter olmalıdır.'); isValid = false;}
                    if (!criteriaChecks.uppercase) { showError(newPasswordInput, 'Şifre en az bir büyük harf içermelidir.'); isValid = false;}
                    if (!criteriaChecks.lowercase) { showError(newPasswordInput, 'Şifre en az bir küçük harf içermelidir.'); isValid = false;}
                    if (!criteriaChecks.number) { showError(newPasswordInput, 'Şifre en az bir rakam içermelidir.'); isValid = false;}
                    if (!criteriaChecks.special) { showError(newPasswordInput, 'Şifre en az bir özel karakter içermelidir.'); isValid = false;}
                }
            }

            // Validate confirm password
            if (confirmPasswordInput) {
                if (confirmPasswordInput.value.trim() === '') {
                    isValid = false;
                    showError(confirmPasswordInput, 'Şifre tekrarı gereklidir.');
                } else if (newPasswordInput && confirmPasswordInput.value !== newPasswordInput.value) {
                    isValid = false;
                    showError(confirmPasswordInput, 'Şifreler eşleşmiyor.');
                }
            }

            if (!isValid) {
                e.preventDefault();
                formCard.classList.add('shake-animation');
                setTimeout(() => {
                    formCard.classList.remove('shake-animation');
                }, 500);
                return false;
            }

            const submitButton = this.querySelector('button[type="submit"]');
            if (submitButton) {
                submitButton.innerHTML = '<span class="spinner"></span> <span class="btn-text">İşleniyor...</span>';
                submitButton.disabled = true;
            }
        });
    }

    // Add floating animation to the form card
    if (formCard) {
        let floatAnimation;
        const startFloatAnimation = () => {
            let startTime = null;
            const duration = 7000;
            const animate = (timestamp) => {
                if (!startTime) startTime = timestamp;
                const elapsed = timestamp - startTime;
                const position = (elapsed % duration) / duration;
                const yOffset = Math.sin(position * Math.PI * 2) * 4;
                formCard.style.transform = `translateY(${yOffset}px)`;
                floatAnimation = requestAnimationFrame(animate);
            };
            floatAnimation = requestAnimationFrame(animate);
        };
        startFloatAnimation();
    }
});

// Function to validate password match
function validatePasswordMatch(password, confirmPasswordValue, confirmInputElement) {
    if (!confirmInputElement) return;
    const formGroup = confirmInputElement.closest('.form-group');
    let errorDiv = formGroup.querySelector('.custom-error-message.password-match-error');

    if (password && confirmPasswordValue && password !== confirmPasswordValue) {
        if (!errorDiv) {
            errorDiv = document.createElement('div');
            errorDiv.className = 'invalid-feedback custom-error-message password-match-error';
            formGroup.appendChild(errorDiv);
        }
        errorDiv.textContent = 'Şifreler eşleşmiyor.';
        errorDiv.style.display = 'block';
        confirmInputElement.classList.add('is-invalid');
    } else {
        if (errorDiv) {
            errorDiv.style.display = 'none';
            errorDiv.textContent = '';
        }
        confirmInputElement.classList.remove('is-invalid');
    }
}

// Function to show error message for a specific input
function showError(inputElement, message) {
    const formGroup = inputElement.closest('.form-group');
    if (!formGroup) return;

    let errorDiv = formGroup.querySelector('.invalid-feedback.custom-error-message');
    if (!errorDiv) {
        errorDiv = document.createElement('div');
        errorDiv.className = 'invalid-feedback custom-error-message';
        // Insert after input-wrapper or input itself
        const inputWrapper = formGroup.querySelector('.input-wrapper');
        if (inputWrapper) {
            inputWrapper.parentNode.insertBefore(errorDiv, inputWrapper.nextSibling);
        } else {
            inputElement.parentNode.insertBefore(errorDiv, inputElement.nextSibling);
        }
    }
    errorDiv.textContent = message;
    errorDiv.style.display = 'block';
    inputElement.classList.add('is-invalid');
}

// Function to clear all custom error messages
function clearAllErrors(formElement) {
    const errorMessages = formElement.querySelectorAll('.invalid-feedback.custom-error-message');
    errorMessages.forEach(msg => {
        msg.textContent = '';
        msg.style.display = 'none';
    });
    const invalidInputs = formElement.querySelectorAll('.is-invalid');
    invalidInputs.forEach(input => input.classList.remove('is-invalid'));
}

// Add CSS for animations and effects
const styleElement = document.createElement('style');
styleElement.textContent = `
    .spinner {
        display: inline-block;
        width: 1rem;
        height: 1rem;
        border: 2px solid rgba(255, 255, 255, 0.3);
        border-radius: 50%;
        border-top-color: #fff;
        animation: spin 1s ease-in-out infinite;
        margin-right: 0.5rem;
        vertical-align: middle;
    }
    
    .btn-text {
        vertical-align: middle;
    }

    @keyframes spin {
        to { transform: rotate(360deg); }
    }

    .change-password-card.shake-animation {
        animation: shake 0.5s cubic-bezier(.36,.07,.19,.97) both;
    }

    @keyframes shake {
        10%, 90% { transform: translate3d(-1px, 0, 0) translateY(var(--float-offset, 0)); }
        20%, 80% { transform: translate3d(2px, 0, 0) translateY(var(--float-offset, 0)); }
        30%, 50%, 70% { transform: translate3d(-3px, 0, 0) translateY(var(--float-offset, 0)); }
        40%, 60% { transform: translate3d(3px, 0, 0) translateY(var(--float-offset, 0)); }
    }
`;
document.head.appendChild(styleElement);
