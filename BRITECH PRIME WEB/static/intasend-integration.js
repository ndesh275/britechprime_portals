// IntaSend Payment Integration - COMPLETELY FIXED
// Fixes: Duplicate functions, proper error handling, and integration checks

const INTASEND_CONFIG = {
    publicKey: 'ISPubKey_live_701b526c-5727-49e6-9b9e-da6f58c648e7',
    secretKey: 'ISSecretKey_live_1d5af0c3-65be-4517-a423-7b838c2d7cef',
    apiUrl: 'https://payment.intasend.com/api/v1',
    environment: 'live'
};

/**
 * CARD-ONLY Payment (No M-Pesa option)
 */
/**
 * Process Card Payment - FIXED TO USE CARD-ONLY
 */
window.processCard = async function() {
    const phone = document.getElementById('cardPhone').value.trim();
    const btn = document.querySelector('#cardForm .submit-payment');
    const status = document.getElementById('cardStatus');

    if (!phone) {
        showStatus('cardStatus', 'Please enter your phone number', 'error');
        return;
    }

    // Validate phone
    const phoneRegex = /^(0|254|\+254)?[17]\d{8}$/;
    if (!phoneRegex.test(phone.replace(/\s/g, ''))) {
        showStatus('cardStatus', 'Invalid phone number. Use: 07XX XXX XXX or 01XX XXX XXX', 'error');
        return;
    }

    btn.disabled = true;
    btn.innerHTML = '<span class="loading-spinner"></span><span>Creating session...</span>';
    showStatus('cardStatus', '🔄 Creating CARD-ONLY payment session...', 'info');

    try {
        // Verify CARD-ONLY payment system is loaded
        if (typeof window.initiateCardOnlyPayment !== 'function') {
            throw new Error('Card payment system not initialized. Please refresh the page.');
        }

        // Get converted amount
        const amount = convertAmount(
            currentPaymentData.originalAmount,
            currentPaymentData.originalCurrency,
            currentPaymentData.selectedCurrency
        );

        console.log('💳 Initiating CARD-ONLY payment:', { amount, currency: currentPaymentData.selectedCurrency });

        // 🔥 USE CARD-ONLY FUNCTION
        const result = await window.initiateCardOnlyPayment(
            amount,
            currentPaymentData.selectedCurrency,
            currentPaymentData.email,
            phone,
            currentPaymentData.invoiceNumber,
            currentPaymentData.customerName
        );

        if (!result.success) {
            throw new Error(result.error || 'Failed to create payment session');
        }

        console.log('✅ Card-only checkout created:', result.checkoutId);
        
        showStatus('cardStatus', '✓ Opening card payment page...', 'success');

        // Open payment window
        const paymentWindow = window.open(
            result.checkoutUrl, 
            '_blank', 
            'width=600,height=700,scrollbars=yes,resizable=yes'
        );

        if (!paymentWindow) {
            window.location.href = result.checkoutUrl;
            return;
        }

        showStatus('cardStatus', '✓ Complete card payment in new window. Checking status...', 'info');

        // Start polling
        pollPaymentStatus(result.checkoutId, result.createdAt);

    } catch (error) {
        console.error('❌ Card payment error:', error);
        showStatus('cardStatus', error.message || 'Payment failed. Please try again.', 'error');
    } finally {
        btn.disabled = false;
        btn.innerHTML = '<span>💳</span><span>Pay with Card</span>';
    }
};

/**
 * CARD-ONLY Payment Function
 * Forces CARD payment only (no M-Pesa option)
 */
/**
 * CARD-ONLY Payment Function
 * Forces CARD payment only (no M-Pesa option)
 * NOTE: IntaSend ALWAYS asks for phone first (standard security), then shows card form
 */
window.initiateCardOnlyPayment = async function(amount, currency, email, phone, invoiceNumber, customerName) {
    try {
        console.log('💳 Creating CARD-ONLY checkout...', { amount, currency, invoiceNumber });
        console.log('ℹ️ IntaSend will ask for phone first (security step), then show CARD form only');

        // Format phone number
        let formattedPhone = phone.replace(/\s+/g, '').replace(/\+/g, '');
        if (formattedPhone.startsWith('0')) {
            formattedPhone = '254' + formattedPhone.substring(1);
        } else if (!formattedPhone.startsWith('254')) {
            formattedPhone = '254' + formattedPhone;
        }

        // Call backend with CARD-ONLY flag
        const response = await fetch('/api/intasend/create-checkout', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                amount: parseFloat(amount),
                currency: currency.toUpperCase(),
                email: email,
                phone: formattedPhone,
                invoice_number: invoiceNumber,
                customer_name: customerName,
                payment_method: 'CARD-ONLY' // 🔥 FORCE CARD ONLY (no M-Pesa option)
            }),
            timeout: 30000
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.message || `Server error: ${response.status}`);
        }

        const data = await response.json();
        
        if (!data.success) {
            throw new Error(data.message || 'Failed to create payment session');
        }

        console.log('✅ CARD-ONLY checkout created:', data.id);

        return {
            success: true,
            checkoutUrl: data.url,
            checkoutId: data.id,
            createdAt: Date.now(),
            message: 'Card payment session created (phone verification is IntaSend standard security)'
        };

    } catch (error) {
        console.error('❌ Card payment error:', error);
        return {
            success: false,
            error: error.message || 'Failed to create card payment session'
        };
    }
};

/**
 * Universal IntaSend Payment Initiator
 * Handles both CARD and M-PESA through unified interface
 */
// window.initiateIntaSendPayment = async function(amount, currency, email, phone, invoiceNumber, customerName) {

/**
 * Universal IntaSend Payment Initiator
 * Handles both CARD and M-PESA through unified interface
 */
// window.initiateIntaSendPayment = async function(amount, currency, email, phone, invoiceNumber, customerName) {
/**
 * Universal IntaSend Payment Initiator
 * Handles both CARD and M-PESA through unified interface
 */
window.initiateIntaSendPayment = async function(amount, currency, email, phone, invoiceNumber, customerName) {
    try {
        console.log('💳 Creating IntaSend checkout...', { amount, currency, invoiceNumber });

        // Format phone number for Kenya
        let formattedPhone = phone.replace(/\s+/g, '').replace(/\+/g, '');
        if (formattedPhone.startsWith('0')) {
            formattedPhone = '254' + formattedPhone.substring(1);
        } else if (!formattedPhone.startsWith('254')) {
            formattedPhone = '254' + formattedPhone;
        }

        // Call backend to create checkout
        const response = await fetch('/api/intasend/create-checkout', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                amount: parseFloat(amount),
                currency: currency.toUpperCase(),
                email: email,
                phone: formattedPhone,
                invoice_number: invoiceNumber,
                customer_name: customerName,
                payment_method: 'ALL' // Allow all methods
            }),
            timeout: 30000
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.message || `Server error: ${response.status}`);
        }

        const data = await response.json();
        
        if (!data.success) {
            throw new Error(data.message || 'Failed to create payment session');
        }

        console.log('✅ Checkout created:', data.id);

        return {
            success: true,
            checkoutUrl: data.url,
            checkoutId: data.id,
            createdAt: Date.now(),
            message: 'Payment session created successfully'
        };

    } catch (error) {
        console.error('❌ IntaSend error:', error);
        return {
            success: false,
            error: error.message || 'Failed to create payment session'
        };
    }
};

/**
 * M-PESA STK Push (KES only)
 */
window.initiateMpesaPayment = async function(amount, phone, invoiceNumber, customerName) {
    try {
        console.log('📱 Initiating M-Pesa STK Push...', { amount, invoiceNumber });

        // Format phone number
        let formattedPhone = phone.replace(/\s+/g, '').replace(/\+/g, '');
        if (formattedPhone.startsWith('0')) {
            formattedPhone = '254' + formattedPhone.substring(1);
        } else if (!formattedPhone.startsWith('254')) {
            formattedPhone = '254' + formattedPhone;
        }

        // Validate M-Pesa number
        if (!formattedPhone.match(/^254[17]\d{8}$/)) {
            throw new Error('Invalid M-Pesa number. Use 07XX XXX XXX or 01XX XXX XXX');
        }

        const response = await fetch('/api/intasend/mpesa-stk', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                amount: parseFloat(amount),
                phone: formattedPhone,
                invoice_number: invoiceNumber,
                customer_name: customerName
            }),
            timeout: 30000
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.message || `Server error: ${response.status}`);
        }

        const data = await response.json();
        
        if (!data.success) {
            throw new Error(data.message || 'Failed to send M-Pesa STK Push');
        }

        console.log('✅ M-Pesa STK sent:', data.checkout_id);

        return {
            success: true,
            checkoutId: data.checkout_id,
            createdAt: Date.now(),
            message: 'M-Pesa STK Push sent successfully'
        };

    } catch (error) {
        console.error('❌ M-Pesa error:', error);
        return {
            success: false,
            error: error.message || 'Failed to send M-Pesa STK Push'
        };
    }
};

/**
 * Check payment status with proper timeout handling
 */
window.checkIntaSendStatus = async function(checkoutId, createdAt) {
    try {
        // Check session age (30 minutes max)
        if (createdAt) {
            const ageMinutes = (Date.now() - createdAt) / (1000 * 60);
            if (ageMinutes > 30) {
                console.warn('⚠️ Session expired:', ageMinutes.toFixed(1), 'minutes old');
                return { 
                    success: false, 
                    state: 'EXPIRED', 
                    expired: true
                };
            }
        }

        const controller = new AbortController();
        const timeout = setTimeout(() => controller.abort(), 10000); // 10s timeout

        const response = await fetch('/api/intasend/check-status', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ checkout_id: checkoutId }),
            signal: controller.signal
        });

        clearTimeout(timeout);

        if (!response.ok) {
            if (response.status === 404) {
                return { success: false, state: 'EXPIRED', expired: true };
            }
            throw new Error(`Status check failed: ${response.status}`);
        }

        const data = await response.json();
        
        // Handle expired sessions
        if (data.expired || data.state === 'EXPIRED') {
            return { 
                success: false, 
                state: 'EXPIRED', 
                expired: true
            };
        }
        
        return data;

    } catch (error) {
        if (error.name === 'AbortError') {
            console.warn('⏱️ Status check timeout');
        } else {
            console.error('❌ Status check error:', error);
        }
        return { success: false, state: 'PENDING' };
    }
};

/**
 * Self-diagnostic check
 */
window.checkIntaSendIntegration = function() {
    const checks = {
        'initiateCardOnlyPayment': typeof window.initiateCardOnlyPayment === 'function',
        'initiateIntaSendPayment': typeof window.initiateIntaSendPayment === 'function',
        'initiateMpesaPayment': typeof window.initiateMpesaPayment === 'function',
        'checkIntaSendStatus': typeof window.checkIntaSendStatus === 'function'
    };
    
    console.log('🔍 IntaSend Integration Check:', checks);
    
    const allGood = Object.values(checks).every(v => v === true);
    
    if (allGood) {
        console.log('✅ IntaSend integration fully loaded (Card-Only + M-Pesa + Status Check)');
    } else {
        console.error('❌ IntaSend integration incomplete:', checks);
    }
    
    return allGood;
};

// Run diagnostic on load
console.log('✅ IntaSend integration loaded (Card-Only + M-Pesa separated)');
setTimeout(() => window.checkIntaSendIntegration(), 100);