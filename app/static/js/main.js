// Бургер-меню
document.addEventListener('DOMContentLoaded', function() {
    const burger = document.querySelector('.burger');
    const nav = document.querySelector('.nav');
    
    if (burger && nav) {
        burger.addEventListener('click', function() {
            nav.classList.toggle('active');
            burger.classList.toggle('active');
        });
        
        // Закрытие меню при клике вне его
        document.addEventListener('click', function(event) {
            if (!nav.contains(event.target) && !burger.contains(event.target)) {
                nav.classList.remove('active');
                burger.classList.remove('active');
            }
        });
    }
    
    // Анимация появления элементов при загрузке
    const cards = document.querySelectorAll('.card');
    cards.forEach((card, index) => {
        card.style.opacity = '0';
        card.style.transform = 'translateY(20px)';
        setTimeout(() => {
            card.style.transition = 'all 0.5s ease';
            card.style.opacity = '1';
            card.style.transform = 'translateY(0)';
        }, index * 100);
    });
    
    // Плавная прокрутка для якорных ссылок
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
    
    // Автоматическое скрытие flash-сообщений через 5 секунд
    const flashMessages = document.querySelectorAll('.flash-message');
    flashMessages.forEach(message => {
        setTimeout(() => {
            message.style.transition = 'opacity 0.5s ease';
            message.style.opacity = '0';
            setTimeout(() => {
                message.remove();
            }, 500);
        }, 5000);
    });
});

// Интерактивные звезды рейтинга
document.addEventListener('DOMContentLoaded', function() {
    const starInputs = document.querySelectorAll('.stars input[type="radio"]');
    const starLabels = document.querySelectorAll('.stars label');
    
    starInputs.forEach((input, index) => {
        input.addEventListener('change', function() {
            const value = parseInt(this.value);
            starLabels.forEach((label, labelIndex) => {
                const span = label.querySelector('span');
                if (labelIndex < value) {
                    span.textContent = '★';
                    span.style.color = '#00ff41';
                } else {
                    span.textContent = '☆';
                    span.style.color = '#444';
                }
            });
        });
        
        // Hover эффект
        const label = input.closest('label');
        if (label) {
            label.addEventListener('mouseenter', function() {
                const value = parseInt(input.value);
                starLabels.forEach((label, labelIndex) => {
                    const span = label.querySelector('span');
                    if (labelIndex < value) {
                        span.style.color = '#00ff41';
                        span.style.textShadow = '0 0 20px #00ff41';
                    }
                });
            });
            
            label.addEventListener('mouseleave', function() {
                const checkedInput = document.querySelector('.stars input[type="radio"]:checked');
                if (checkedInput) {
                    const value = parseInt(checkedInput.value);
                    starLabels.forEach((label, labelIndex) => {
                        const span = label.querySelector('span');
                        if (labelIndex < value) {
                            span.style.color = '#00ff41';
                        } else {
                            span.style.color = '#444';
                        }
                        span.style.textShadow = '';
                    });
                } else {
                    starLabels.forEach((label) => {
                        const span = label.querySelector('span');
                        span.style.color = '#444';
                        span.style.textShadow = '';
                    });
                }
            });
        }
    });
});


