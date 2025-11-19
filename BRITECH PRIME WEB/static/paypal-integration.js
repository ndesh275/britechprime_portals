// PayPal Payment Integration for BriTech Prime - PRODUCTION READY

const PAYPAL_CONFIG = {
    clientId: 'AVW2xzmveGLJkCMlPC3-rJQc0SKftxZ2iwyEK5phrPILMdC0INqgUeeGNPLecLcXIC22r0gq0GM5MKzj',
    environment: 'live', // Change to 'live' for production
    currency: 'USD'
};

let paypalSDKLoaded = false;
let paypalLoadPromise = null;

/**
 * Load PayPal SDK dynamically
 */
window.loadPayPalSDK = function(currency = 'USD') {
    // If already loaded with same currency, return existing
    if (paypalSDKLoaded && window.paypal) {
        console.log('✅ PayPal SDK already loaded');
        return Promise.resolve(window.paypal);
    }
    
    // If loading, return existing promise
    if (paypalLoadPromise) {
        return paypalLoadPromise;
    }
    
    paypalLoadPromise = new Promise((resolve, reject) => {
        // Check if already in page
        if (window.paypal) {
            paypalSDKLoaded = true;
            resolve(window.paypal);
            return;
        }
        
        console.log('📦 Loading PayPal SDK...');
        
        // Remove any existing PayPal script
        const existingScript = document.querySelector('script[src*="paypal.com/sdk"]');
        if (existingScript) {
            existingScript.remove();
        }
        
        // Create new script tag
        const script = document.createElement('script');
        script.src = `https://www.paypal.com/sdk/js?client-id=${PAYPAL_CONFIG.clientId}&currency=${currency}&intent=capture&disable-funding=credit,card`;
        script.async = true;
        script.setAttribute('data-sdk-integration-source', 'button-factory');
        
        script.onload = () => {
            paypalSDKLoaded = true;
            console.log('✅ PayPal SDK loaded successfully');
            resolve(window.paypal);
        };
        
        script.onerror = (error) => {
            console.error('❌ Failed to load PayPal SDK:', error);
            paypalLoadPromise = null;
            reject(new Error('Failed to load PayPal SDK. Please check your connection.'));
        };
        
        document.head.appendChild(script);
    });
    
    return paypalLoadPromise;
};

/**
 * Initialize PayPal buttons in a container
 */
window.initializePayPalButtons = async function(containerId, amount, currency, invoiceNumber, serviceType, onSuccess, onError) {
    try {
        console.log('💰 Initializing PayPal buttons...');
        
        const paypal = await window.loadPayPalSDK(currency);
        
        const container = document.getElementById(containerId);
        if (!container) {
            throw new Error('PayPal container not found');
        }
        
        // Clear container
        container.innerHTML = '';
        
        // Render PayPal buttons
        paypal.Buttons({
            style: {
                layout: 'vertical',
                color: 'gold',
                shape: 'rect',
                label: 'paypal',
                height: 50
            },
            
            createOrder: function(data, actions) {
                console.log('📝 Creating PayPal order...');
                return actions.order.create({
                    purchase_units: [{
                        reference_id: invoiceNumber,
                        description: `Payment for ${serviceType} - Invoice ${invoiceNumber}`,
                        amount: {
                            currency_code: currency,
                            value: parseFloat(amount).toFixed(2)
                        }
                    }],
                    application_context: {
                        brand_name: 'BriTech Prime',
                        shipping_preference: 'NO_SHIPPING',
                        user_action: 'PAY_NOW'
                    }
                });
            },
            
            onApprove: async function(data, actions) {
                try {
                    console.log('✅ Payment approved, capturing...');
                    const order = await actions.order.capture();
                    console.log('💰 Payment captured:', order);
                    
                    const transactionId = order.purchase_units[0].payments.captures[0].id;
                    
                    if (onSuccess) {
                        await onSuccess(transactionId, order);
                    }
                    
                } catch (error) {
                    console.error('❌ Capture error:', error);
                    if (onError) {
                        onError(error);
                    }
                }
            },
            
            onError: function(err) {
                console.error('❌ PayPal error:', err);
                if (onError) {
                    onError(err);
                }
            },
            
            onCancel: function(data) {
                console.log('⚠️ Payment cancelled by user');
                if (onError) {
                    onError(new Error('Payment cancelled'));
                }
            }
            
        }).render(`#${containerId}`);
        
        console.log('✅ PayPal buttons rendered');
        return true;
        
    } catch (error) {
        console.error('❌ PayPal initialization error:', error);
        if (onError) {
            onError(error);
        }
        return false;
    }
};

console.log('✅ PayPal integration loaded (LIVE mode)');