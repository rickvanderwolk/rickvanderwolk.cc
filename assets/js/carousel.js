// Image carousels on the homepage (see buildProjectsHtml in functions.php).
// The slides scroll sideways with snap points, so touch swiping is native;
// the arrows scroll one slide and wrap around, the dots follow along.

document.querySelectorAll('.carousel').forEach((carousel) => {
    const slides = carousel.querySelector('.slides');
    const dots = carousel.querySelectorAll('.dot');
    const count = slides.children.length;

    const current = () => Math.round(slides.scrollLeft / slides.clientWidth);

    const go = (index) => {
        const target = (index + count) % count;
        slides.scrollTo({ left: target * slides.clientWidth, behavior: 'smooth' });
    };

    carousel.querySelector('.prev').addEventListener('click', () => go(current() - 1));
    carousel.querySelector('.next').addEventListener('click', () => go(current() + 1));

    const update = () => {
        const i = current();
        dots.forEach((dot, j) => dot.classList.toggle('active', i === j));
    };
    slides.addEventListener('scroll', update, { passive: true });
    update();
});
