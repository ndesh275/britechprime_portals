// M-Pesa Payment Integration for BriTech Prime Client Portal

// M-Pesa API Configuration
const MPESA_CONFIG = {
    // ⚠️ REPLACE THESE WITH YOUR ACTUAL M-PESA CREDENTIALS FROM SAFARICOM DARAJA
    consumerKey: 'yyBDB7h8jWLfBDDW7XoX0jmFmdqiB6u2PmAO9KuhqK6BGO9Q', // Get from https://developer.safaricom.co.ke
    consumerSecret: 'wRdgNn8IPGPYqiUS3GHdxwXFFXc9BpQA7G4tfcUiROfjgVf0TEOo0w79RSziRpbN',
    businessShortCode: 'YOUR_SHORTCODE', // Your Paybill/Till number
    passkey: 'YOUR_PASSKEY', // Get from Daraja portal
    callbackUrl: window.location.origin + '/api/mpesa/callback',
    apiUrl: 'https://api.safaricom.co.ke', // LIVE URL (remove 'sandbox.' for production)
    environment: 'live' // Changed to live
};

// ⚠️ TO ENABLE M-PESA:
// 1. Register at https://developer.safaricom.co.ke
// 2. Create an app to get Consumer Key & Secret
// 3. Get your Paybill/Till number shortcode
// 4. Request passkey from Safaricom
// 5. Replace the values above

/**
 * Initialize M-Pesa STK Push payment
 */
/**
 * M-Pesa Payment Integration
 * Handles STK Push and payment verification
 */

/**
 * Initiate M-Pesa STK Push
 */
window.initiateMpesaPayment = async function(amount, phone, reference, description) {
    try {
        console.log('📱 Initiating M-Pesa payment:', { amount, phone, reference });

        // Format phone number to 254XXXXXXXXX
        let formattedPhone = phone.replace(/\s/g, '');
        if (formattedPhone.startsWith('0')) {
            formattedPhone = '254' + formattedPhone.substring(1);
        } else if (formattedPhone.startsWith('+254')) {
            formattedPhone = formattedPhone.substring(1);
        } else if (!formattedPhone.startsWith('254')) {
            formattedPhone = '254' + formattedPhone;
        }

        const response = await fetch('/api/mpesa/stk-push', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                amount: amount,
                phone: formattedPhone,
                reference: reference,
                description: description
            })
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.message || 'M-Pesa request failed');
        }

        const data = await response.json();
        
        if (!data.success) {
            throw new Error(data.message || 'M-Pesa STK Push failed');
        }

        console.log('✅ M-Pesa STK Push initiated:', data);

        return {
            success: true,
            CheckoutRequestID: data.CheckoutRequestID,
            MerchantRequestID: data.MerchantRequestID
        };

    } catch (error) {
        console.error('❌ M-Pesa payment error:', error);
        return {
            success: false,
            error: error.message || 'Failed to initiate M-Pesa payment'
        };
    }
};

/**
 * Check M-Pesa payment status
 */
window.checkMpesaStatus = async function(checkoutRequestId) {
    try {
        console.log('🔍 Checking M-Pesa status:', checkoutRequestId);

        const response = await fetch('/api/mpesa/query', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                CheckoutRequestID: checkoutRequestId
            })
        });

        if (!response.ok) {
            throw new Error('Status check failed');
        }

        const data = await response.json();
        
        console.log('M-Pesa status:', data);

        return {
            success: data.success,
            ResultCode: data.ResultCode,
            ResultDesc: data.ResultDesc,
            MpesaReceiptNumber: data.MpesaReceiptNumber
        };

    } catch (error) {
        console.error('❌ M-Pesa status check error:', error);
        return {
            success: false,
            error: error.message
        };
    }
};

console.log('✅ M-Pesa integration loaded');