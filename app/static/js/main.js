// CogniRetain Client JavaScript Helpers

function openModal(modalId) {
  const modal = document.getElementById(modalId);
  if (modal) {
    modal.style.display = 'flex';
    if (!modal.dataset.clickBound) {
      modal.dataset.clickBound = "true";
      modal.addEventListener('click', function(event) {
        if (event.target === modal) {
          const id = modal.id || '';
          if (
            id === 'segmentationLoadingModal' ||
            id === 'questionGenLoadingModal' ||
            id === 'blockingDailyReviewModal' ||
            id === 'blockingInClassTaskModal' ||
            id === 'longtextPrimingModal' ||
            modal.getAttribute('data-prevent-close') === 'true'
          ) {
            return;
          }
          closeModal(id);
        }
      });
    }
  }
}

function closeModal(modalId) {
  const modal = document.getElementById(modalId);
  if (modal) {
    modal.style.display = 'none';
  }
}

// Global click-outside listener for static/pre-opened modals
document.addEventListener('click', function(event) {
  if (event.target && event.target.classList && event.target.classList.contains('modal-backdrop')) {
    const modalId = event.target.id || '';
    if (
      modalId === 'segmentationLoadingModal' ||
      modalId === 'questionGenLoadingModal' ||
      modalId === 'blockingDailyReviewModal' ||
      modalId === 'blockingInClassTaskModal' ||
      modalId === 'longtextPrimingModal' ||
      event.target.getAttribute('data-prevent-close') === 'true'
    ) {
      return;
    }
    event.target.style.display = 'none';
  }
});

// Toggle Password Input Visibility Helper (Font Awesome & SVG support)
function togglePasswordInput(inputId, btnElement) {
  const input = document.getElementById(inputId);
  if (!input) return;
  const icon = btnElement ? btnElement.querySelector('i, svg') : null;
  if (input.type === 'password') {
    input.type = 'text';
    if (icon) {
      if (icon.tagName.toLowerCase() === 'i') {
        icon.className = 'fa-solid fa-eye-slash';
      } else {
        icon.innerHTML = '<path d="M9.88 9.88a3 3 0 1 0 4.24 4.24"></path><path d="M10.73 5.08A10.43 10.43 0 0 1 12 5c7 0 10 7 10 7a13.16 13.16 0 0 1-1.67 2.68"></path><path d="M6.61 6.61A13.52 13.52 0 0 0 2 12s3 7 10 7a9.74 9.74 0 0 0 5.39-1.61"></path><line x1="2" x2="22" y1="2" y2="22"></line>';
      }
    }
  } else {
    input.type = 'password';
    if (icon) {
      if (icon.tagName.toLowerCase() === 'i') {
        icon.className = 'fa-solid fa-eye';
      } else {
        icon.innerHTML = '<path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"></path><circle cx="12" cy="12" r="3"></circle>';
      }
    }
  }
}

// Toggle Sidebar Sub-Items Collapse / Uncollapse Function
function toggleNavGroup(event, groupId) {
  if (event) {
    event.stopPropagation();
    event.preventDefault();
  }
  const group = document.getElementById(groupId);
  if (group) {
    const subItems = group.querySelector('.nav-sub-items');
    const chevron = group.querySelector('.nav-chevron-icon');
    if (subItems) {
      const isHidden = (subItems.style.display === 'none');
      subItems.style.display = isHidden ? 'flex' : 'none';
      if (chevron) {
        chevron.style.transform = isHidden ? 'rotate(0deg)' : 'rotate(-90deg)';
      }
    }
  }
}

// Profile Dropdown Popup Toggle Function
function toggleProfileDropdown(event) {
  if (event) {
    event.stopPropagation();
  }
  const dropdown = document.getElementById('userProfileDropdown');
  if (dropdown) {
    const isHidden = (dropdown.style.display === 'none' || dropdown.style.display === '');
    dropdown.style.display = isHidden ? 'flex' : 'none';
  }
}

// Close profile dropdown when clicking outside
document.addEventListener('click', (e) => {
  const dropdown = document.getElementById('userProfileDropdown');
  const userProfileBtn = document.querySelector('.user-profile');
  if (dropdown && dropdown.style.display === 'flex') {
    if (!dropdown.contains(e.target) && (!userProfileBtn || !userProfileBtn.contains(e.target))) {
      dropdown.style.display = 'none';
    }
  }
});

// Right Sidebar Collapse Toggle Function
function toggleRightSidebar() {
  const layout = document.querySelector('.three-column-layout') || document.querySelector('.expanded-reader-grid');
  const expandBtn = document.getElementById('rightSidebarExpandBtn');
  const backdrop = document.getElementById('sidebarMobileBackdrop');
  
  if (layout) {
    layout.classList.toggle('right-sidebar-collapsed');
    const isCollapsed = layout.classList.contains('right-sidebar-collapsed');
    
    // Only save preference for desktop (> 991px)
    if (window.innerWidth > 991) {
      localStorage.setItem('right_sidebar_collapsed', isCollapsed);
    }

    if (expandBtn) {
      if (isCollapsed) {
        expandBtn.classList.add('visible');
      } else {
        expandBtn.classList.remove('visible');
      }
    }

    if (backdrop) {
      // Backdrop click-catcher ONLY active on mobile/tablet (<= 991px)
      if (window.innerWidth <= 991 && !isCollapsed) {
        backdrop.style.display = 'block';
      } else {
        backdrop.style.display = 'none';
      }
    }
  }
}

// Ensure backdrop is always hidden if resized to desktop (> 991px)
window.addEventListener('resize', () => {
  const backdrop = document.getElementById('sidebarMobileBackdrop');
  if (backdrop && window.innerWidth > 991) {
    backdrop.style.display = 'none';
  }
});

// Collapsible Tree Accordion Toggle Init
document.addEventListener('DOMContentLoaded', () => {
  // Restore Right Sidebar Collapsed State
  const layout = document.querySelector('.three-column-layout') || document.querySelector('.expanded-reader-grid');
  const expandBtn = document.getElementById('rightSidebarExpandBtn');
  if (layout) {
    // On mobile / tablet screens (<= 991px), ALWAYS start collapsed so student immediately sees reading content
    if (window.innerWidth <= 991) {
      layout.classList.add('right-sidebar-collapsed');
      if (expandBtn) expandBtn.classList.add('visible');
    } else {
      const isRightCollapsed = localStorage.getItem('right_sidebar_collapsed') === 'true';
      if (isRightCollapsed) {
        layout.classList.add('right-sidebar-collapsed');
        if (expandBtn) expandBtn.classList.add('visible');
      } else {
        layout.classList.remove('right-sidebar-collapsed');
        if (expandBtn) expandBtn.classList.remove('visible');
      }
    }
  }

  // Sidebar Collapse Toggle Logic (Desktop)
  const container = document.querySelector('.app-container');
  const sidebarBtn = document.getElementById('sidebarToggleBtn');
  const topbarBtn = document.getElementById('topbarToggleBtn');

  if (container) {
    const isCollapsed = localStorage.getItem('sidebar_collapsed') === 'true';
    if (isCollapsed) {
      container.classList.add('sidebar-collapsed');
    }

    const toggleSidebar = () => {
      container.classList.toggle('sidebar-collapsed');
      const newState = container.classList.contains('sidebar-collapsed');
      localStorage.setItem('sidebar_collapsed', newState);
      setTimeout(() => {
        window.dispatchEvent(new Event('resize'));
        if (typeof Chart !== 'undefined' && Chart.instances) {
          Object.keys(Chart.instances).forEach(id => {
            Chart.instances[id].resize();
          });
        }
      }, 180);
    };

    if (sidebarBtn) sidebarBtn.addEventListener('click', toggleSidebar);
    if (topbarBtn) topbarBtn.addEventListener('click', toggleSidebar);
  }

  // Mobile Sidebar Toggle Logic (< 992px)
  const sidebar = document.getElementById('mainSidebar');
  const mobileMenuBtn = document.getElementById('mobileMenuBtn');
  const mobileMenuIcon = document.getElementById('mobileMenuIcon');
  const mobileOverlay = document.getElementById('mobileOverlay');

  function isMobileView() {
    return window.innerWidth < 992;
  }

  function openMobileSidebar() {
    if (sidebar) {
      sidebar.classList.add('mobile-open');
    }
    if (mobileOverlay) {
      mobileOverlay.classList.add('active');
    }
    if (mobileMenuIcon) {
      mobileMenuIcon.className = 'fa-solid fa-xmark';
    }
    document.body.style.overflow = 'hidden';
  }

  function closeMobileSidebar() {
    if (sidebar) {
      sidebar.classList.remove('mobile-open');
    }
    if (mobileOverlay) {
      mobileOverlay.classList.remove('active');
    }
    if (mobileMenuIcon) {
      mobileMenuIcon.className = 'fa-solid fa-bars';
    }
    document.body.style.overflow = '';
  }

  if (mobileMenuBtn) {
    mobileMenuBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      if (sidebar && sidebar.classList.contains('mobile-open')) {
        closeMobileSidebar();
      } else {
        openMobileSidebar();
      }
    });
  }

  // Close mobile sidebar when clicking overlay
  if (mobileOverlay) {
    mobileOverlay.addEventListener('click', closeMobileSidebar);
  }

  // Close mobile sidebar when clicking any nav link
  if (sidebar) {
    const navLinks = sidebar.querySelectorAll('a.nav-item, a.nav-sub-item');
    navLinks.forEach(link => {
      link.addEventListener('click', () => {
        if (isMobileView()) {
          closeMobileSidebar();
        }
      });
    });
  }

  // Auto-close mobile sidebar on window resize to desktop
  let prevIsMobile = isMobileView();
  window.addEventListener('resize', () => {
    const nowMobile = isMobileView();
    if (prevIsMobile && !nowMobile) {
      closeMobileSidebar();
    }
    prevIsMobile = nowMobile;
  });

  const moduleHeaders = document.querySelectorAll('.accordion-module-header');
  moduleHeaders.forEach(header => {
    header.addEventListener('click', () => {
      const content = header.nextElementSibling;
      const icon = header.querySelector('.arrow-icon');
      if (content) {
        content.classList.toggle('collapsed');
        if (icon) {
          icon.classList.toggle('collapsed-icon');
        }
      }
    });
  });

  // Chapter Level Accordion Toggle
  const chapterHeaders = document.querySelectorAll('.accordion-chapter-header');
  chapterHeaders.forEach(header => {
    header.addEventListener('click', (e) => {
      e.stopPropagation();
      const content = header.nextElementSibling;
      const icon = header.querySelector('.chapter-arrow-icon');
      if (content && content.classList.contains('subchapter-tree-list')) {
        content.classList.toggle('collapsed');
        if (icon) {
          icon.classList.toggle('collapsed-icon');
        }
      }
    });
  });

  // Global CRUD Verification Toast Modal Trigger & Auto Dismiss
  const urlParams = new URLSearchParams(window.location.search);
  const msgParam = urlParams.get('msg') || urlParams.get('success');

  if (msgParam) {
    const successModal = document.getElementById('crudSuccessModal');
    const successMsg = document.getElementById('crudSuccessMessage');
    
    if (successModal && successMsg) {
      successMsg.innerText = msgParam !== '1' ? msgParam : 'Aksi CRUD berhasil dilakukan!';
      successModal.style.display = 'flex';

      // Auto dismiss after 1.5 seconds (spersekian detik)
      setTimeout(() => {
        successModal.style.display = 'none';
      }, 1500);

      // Clean up URL parameter cleanly
      urlParams.delete('msg');
      urlParams.delete('success');
      const cleanSearch = urlParams.toString() ? '?' + urlParams.toString() : '';
      const cleanUrl = window.location.pathname + cleanSearch;
      window.history.replaceState({}, document.title, cleanUrl);
    }
  }
});
