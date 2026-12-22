// Small progressive enhancement: confirm before hiding a product.
document.addEventListener("submit", (event) => {
  if (event.target.matches('form[action*="/delete"]')) {
    if (!window.confirm("Hide this product from the public shop?")) event.preventDefault();
  }
});
