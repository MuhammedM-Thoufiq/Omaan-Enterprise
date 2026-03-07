document.addEventListener('DOMContentLoaded', function () {

    // Splash Screen
    var splashScreen = document.getElementById('splash-screen');
    if (splashScreen) {
        setTimeout(function () {
            splashScreen.classList.add('hidden');
            setTimeout(function () {
                splashScreen.style.display = 'none';
            }, 800);
        }, 3500);
    }

    // Navigation
    var navbar = document.getElementById('navbar');
    var navToggle = document.getElementById('navToggle');
    var navMenu = document.getElementById('navMenu');

    window.addEventListener('scroll', function () {
        if (window.scrollY > 100) {
            if (navbar) navbar.classList.add('scrolled');
        } else {
            if (navbar) navbar.classList.remove('scrolled');
        }
    });

    if (navToggle) {
        navToggle.addEventListener('click', function () {
            if (navMenu) navMenu.classList.toggle('active');
        });
    }

    // Close mobile menu on link click
    var navLinks = document.querySelectorAll('.nav-link');
    for (var i = 0; i < navLinks.length; i++) {
        navLinks[i].addEventListener('click', function () {
            if (navMenu) navMenu.classList.remove('active');
        });
    }

    // Butterfly Animation on Scroll
    var butterfly = document.getElementById('butterfly');
    var lastScrollTime = 0;

    window.addEventListener('scroll', function () {
        var currentTime = Date.now();
        if (currentTime - lastScrollTime > 2000) {
            lastScrollTime = currentTime;
            triggerButterfly();
        }
    });

    function triggerButterfly() {
        if (butterfly) {
            butterfly.classList.remove('flying');
            butterfly.style.top = Math.random() * 50 + 20 + '%';
            void butterfly.offsetWidth;
            butterfly.classList.add('flying');
            setTimeout(function () {
                butterfly.classList.remove('flying');
            }, 1000);
        }
    }

    // Flash Messages
    var flashCloseButtons = document.querySelectorAll('.flash-close');
    for (var i = 0; i < flashCloseButtons.length; i++) {
        flashCloseButtons[i].addEventListener('click', function () {
            this.parentElement.remove();
        });
    }

    // Auto-hide flash messages
    var flashMessages = document.querySelectorAll('.flash-message');
    for (var i = 0; i < flashMessages.length; i++) {
        (function (message) {
            setTimeout(function () {
                if (message && message.parentNode) {
                    message.remove();
                }
            }, 5000);
        })(flashMessages[i]);
    }

    console.log('Khisar\'s Boutique - Loaded Successfully!');
});

// WhatsApp Ordering
var whatsappAttempts = 0;

function orderViaWhatsApp(productName, sizes) {
    var phoneNumber = '919159768476';
    var message = encodeURIComponent(
        'Hi! I\'m interested in ordering:\n\n' +
        'Product: ' + productName + '\n' +
        'Available Sizes: ' + sizes + '\n\n' +
        'Please provide more details.'
    );

    var whatsappUrl = 'https://wa.me/' + phoneNumber + '?text=' + message;

    whatsappAttempts++;

    var newWindow = window.open(whatsappUrl, '_blank');

    setTimeout(function () {
        if (!newWindow || newWindow.closed || typeof newWindow.closed === 'undefined') {
            if (whatsappAttempts >= 2) {
                showWhatsAppPopup();
                whatsappAttempts = 0;
            }
        }
    }, 1000);
}

function showWhatsAppPopup() {
    var popup = document.getElementById('whatsappPopup');
    if (popup) {
        popup.classList.add('active');
    }
}

function closeWhatsAppPopup() {
    var popup = document.getElementById('whatsappPopup');
    if (popup) {
        popup.classList.remove('active');
    }
}

// Image Lightbox Feature
document.addEventListener('DOMContentLoaded', function () {
    var productImages = document.querySelectorAll('.product-image');
    var lightbox = document.getElementById('imageLightbox');
    var lightboxImage = document.getElementById('lightboxImage');

    if (lightbox && lightboxImage) {
        productImages.forEach(function (img) {
            img.addEventListener('click', function () {
                lightboxImage.src = this.src;
                lightbox.classList.add('active');
                document.body.style.overflow = 'hidden'; // Prevent scrolling
            });
        });
    }
});

function closeLightbox(event) {
    var lightbox = document.getElementById('imageLightbox');
    // Close if clicked on the overlay background or close button
    if (event.target === lightbox || event.target.classList.contains('lightbox-close')) {
        lightbox.classList.remove('active');
        document.body.style.overflow = ''; // Restore scrolling
        setTimeout(function() {
            document.getElementById('lightboxImage').src = '';
        }, 300);
    }
}