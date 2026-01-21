// SmartNotAI Side Menu Functionality
document.addEventListener('DOMContentLoaded', function() {
  'use strict';
  
  // Elements
  const layoutMenu = document.getElementById('layout-menu');
  const layoutMenuToggle = document.querySelector('.layout-menu-toggle');
  const layoutOverlay = document.querySelector('.layout-overlay');
  const menuItems = document.querySelectorAll('.menu-item.has-sub');
  
  // Add active class to current menu item based on URL
  const currentPath = window.location.pathname;
  const menuLinks = document.querySelectorAll('.menu-link');
  
  menuLinks.forEach(link => {
    const href = link.getAttribute('href');
    if (href && href !== 'javascript:void(0);' && (href === currentPath || currentPath.startsWith(href))) {
      // Add active class to the menu item
      link.closest('.menu-item').classList.add('active');
      
      // If it's in a submenu, open the parent menu
      const parentMenuItem = link.closest('.menu-sub')?.closest('.menu-item');
      if (parentMenuItem) {
        parentMenuItem.classList.add('open', 'active');
      }
    }
  });
  
  // Toggle submenu on click
  document.addEventListener('click', e => {
    const menuToggle = e.target.closest('.menu-toggle');
    if (menuToggle) {
      const menuItem = menuToggle.closest('.menu-item');
      
      // Toggle the clicked menu item
      menuItem.classList.toggle('open');
      
      // Add ripple effect
      const rect = menuToggle.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      
      const ripple = document.createElement('span');
      ripple.classList.add('menu-ripple');
      ripple.style.left = `${x}px`;
      ripple.style.top = `${y}px`;
      
      menuToggle.appendChild(ripple);
      
      setTimeout(() => {
        ripple.remove();
      }, 600);
      
      e.preventDefault();
    }
  });
  
  // Toggle menu on mobile
  if (layoutMenuToggle) {
    layoutMenuToggle.addEventListener('click', e => {
      document.body.classList.toggle('layout-menu-expanded');
      
      // For mobile devices
      if (window.innerWidth < 1200) {
        layoutMenu.classList.toggle('show');
        layoutOverlay?.classList.toggle('show');
      } else {
        // For desktop - toggle collapsed state
        document.body.classList.toggle('layout-menu-collapsed');
      }
      
      e.preventDefault();
    });
  }
  
  // Close menu when clicking on overlay
  if (layoutOverlay) {
    layoutOverlay.addEventListener('click', e => {
      document.body.classList.remove('layout-menu-expanded');
      layoutMenu.classList.remove('show');
      layoutOverlay.classList.remove('show');
    });
  }
  
  // Add hover effect for menu items
  const menuItemsAll = document.querySelectorAll('.menu-item');
  
  menuItemsAll.forEach(item => {
    item.addEventListener('mouseenter', () => {
      if (document.body.classList.contains('layout-menu-collapsed') && 
          window.innerWidth >= 1200) {
        item.classList.add('hover-open');
      }
    });
    
    item.addEventListener('mouseleave', () => {
      item.classList.remove('hover-open');
    });
  });
  
  // Add ripple effect to all menu links
  document.querySelectorAll('.menu-link, .menu-toggle').forEach(link => {
    link.addEventListener('click', e => {
      const rect = link.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      
      const ripple = document.createElement('span');
      ripple.classList.add('menu-ripple');
      ripple.style.left = `${x}px`;
      ripple.style.top = `${y}px`;
      
      link.appendChild(ripple);
      
      setTimeout(() => {
        ripple.remove();
      }, 600);
    });
  });
  
  // Handle theme change to update menu styles
  const observer = new MutationObserver(mutations => {
    mutations.forEach(mutation => {
      if (mutation.attributeName === 'data-bs-theme') {
        // Theme has changed, update menu styles if needed
        const theme = document.documentElement.getAttribute('data-bs-theme');
        // You can add specific theme-related code here if needed
      }
    });
  });
  
  observer.observe(document.documentElement, { attributes: true });
  
  // Add CSS for ripple effect if not already in the CSS file
  if (!document.getElementById('menu-ripple-style')) {
    const style = document.createElement('style');
    style.id = 'menu-ripple-style';
    style.textContent = `
      .menu-ripple {
        position: absolute;
        background: rgba(var(--bs-primary-rgb), 0.2);
        border-radius: 50%;
        transform: scale(0);
        animation: menu-ripple 0.6s linear;
        pointer-events: none;
        z-index: 0;
      }
      
      @keyframes menu-ripple {
        to {
          transform: scale(4);
          opacity: 0;
        }
      }
    `;
    document.head.appendChild(style);
  }
});
