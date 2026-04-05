import { Chart } from "@/components/ui/chart"
import * as bootstrap from "bootstrap"

document.addEventListener("DOMContentLoaded", () => {
  // Toggle sidebar on mobile
  const toggleSidebarButtons = document.querySelectorAll(".toggle-sidebar")
  if (toggleSidebarButtons.length > 0) {
    toggleSidebarButtons.forEach((button) => {
      button.addEventListener("click", () => {
        const sidebar = document.querySelector(".sidebar")
        sidebar.classList.toggle("active")

        // Log to console for debugging
        console.log("Toggle sidebar clicked, sidebar classes:", sidebar.classList)
      })
    })
  }

  // Close sidebar when clicking outside of it
  document.addEventListener("click", (e) => {
    const sidebar = document.querySelector(".sidebar")
    const toggleButtons = document.querySelectorAll(".toggle-sidebar")

    // Check if sidebar is active and click is outside sidebar and not on toggle button
    if (sidebar && sidebar.classList.contains("active")) {
      let clickedOnToggle = false
      toggleButtons.forEach((button) => {
        if (button.contains(e.target)) {
          clickedOnToggle = true
        }
      })

      if (!sidebar.contains(e.target) && !clickedOnToggle) {
        sidebar.classList.remove("active")
      }
    }
  })

  // Initialize tooltips
  var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'))
  var tooltipList = tooltipTriggerList.map((tooltipTriggerEl) => new bootstrap.Tooltip(tooltipTriggerEl))

  // Initialize popovers
  var popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'))
  var popoverList = popoverTriggerList.map((popoverTriggerEl) => new bootstrap.Popover(popoverTriggerEl))

  // Add active class to current sidebar menu item
  const currentLocation = window.location.pathname
  const menuItems = document.querySelectorAll(".sidebar-menu a")
  menuItems.forEach((item) => {
    if (item.getAttribute("href") === currentLocation) {
      item.parentElement.classList.add("active")
    }
  })

  // Confirmation for delete actions
  const deleteButtons = document.querySelectorAll(".delete-btn")
  deleteButtons.forEach((button) => {
    button.addEventListener("click", (e) => {
      if (!confirm("Are you sure you want to delete this item?")) {
        e.preventDefault()
      }
    })
  })

  // Form validation
  const forms = document.querySelectorAll(".needs-validation")
  Array.from(forms).forEach((form) => {
    form.addEventListener(
      "submit",
      (event) => {
        if (!form.checkValidity()) {
          event.preventDefault()
          event.stopPropagation()
        }
        form.classList.add("was-validated")
      },
      false,
    )
  })

  // Charts (if any)
  const chartElements = document.querySelectorAll(".chart-container")
  if (chartElements.length > 0 && typeof Chart !== "undefined") {
    // Sample chart initialization
    chartElements.forEach((container) => {
      const ctx = container.querySelector("canvas").getContext("2d")
      const chartType = container.dataset.chartType || "bar"
      const chartData = JSON.parse(container.dataset.chartData || "{}")

      new Chart(ctx, {
        type: chartType,
        data: chartData,
        options: {
          responsive: true,
          maintainAspectRatio: false,
        },
      })
    })
  }

  // Animate elements when they come into view
  const animateElements = document.querySelectorAll(".animate-on-scroll")
  if (animateElements.length > 0 && "IntersectionObserver" in window) {
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("fade-in")
          observer.unobserve(entry.target)
        }
      })
    })

    animateElements.forEach((element) => {
      observer.observe(element)
    })
  }
})
