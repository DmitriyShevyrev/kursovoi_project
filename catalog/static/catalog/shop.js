// Close status messages without a framework; forms and links work without JS.
document.addEventListener("click", (event) => {
    const close = event.target.closest(".feedback-close");
    if (close) close.closest(".feedback")?.remove();
});
