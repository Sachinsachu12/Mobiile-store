/* ==========================================================================
   RAJA MOBILE STORE - FRONTEND APPLICATION SCRIPT
   ========================================================================== */

// Global State
let allProducts = [];
let comparisonIds = new Set(JSON.parse(localStorage.getItem('raja_compare_ids') || '[]'));
let activeCategory = 'all';
let maxPrice = 1500;
let minRating = 0;
let searchQuery = '';

// Chart Instances (to destroy and recreate on update)
let revenuePieChart = null;
let efficiencyScatterChart = null;
let modalSentimentChart = null;
let modalSalesForecastChart = null;

// Initialize Page
document.addEventListener('DOMContentLoaded', () => {
    initNavigation();
    initFilters();
    initForms();
    loadCatalog();
    updateComparisonBadge();
});

// Navigation Toggle
function initNavigation() {
    const navLinks = document.querySelectorAll('.nav-link');
    const tabPanes = document.querySelectorAll('.tab-pane');
    
    navLinks.forEach(link => {
        link.addEventListener('click', () => {
            const targetTab = link.getAttribute('data-tab');
            
            // Remove active classes
            navLinks.forEach(l => l.classList.remove('active'));
            tabPanes.forEach(p => p.classList.remove('active'));
            
            // Add active class
            link.classList.add('active');
            const targetPane = document.getElementById(targetTab);
            targetPane.classList.add('active');
            
            // Tab Specific Actions
            if (targetTab === 'compare-tab') {
                loadComparisonStudio();
            } else if (targetTab === 'analytics-tab') {
                loadAnalyticsDashboard();
            } else if (targetTab === 'store-tab') {
                loadCatalog();
            }
        });
    });
}

// Filters & Sidebar Inputs
function initFilters() {
    const searchInput = document.getElementById('search-input');
    const priceSlider = document.getElementById('price-slider');
    const priceVal = document.getElementById('price-val');
    const categoryButtons = document.querySelectorAll('.cat-btn');
    const ratingButtons = document.querySelectorAll('.rating-btn');
    const clearFiltersBtn = document.getElementById('clear-filters-btn');
    
    // Search input (with debounce)
    let searchTimeout;
    searchInput.addEventListener('input', (e) => {
        clearTimeout(searchTimeout);
        searchTimeout = setTimeout(() => {
            searchQuery = e.target.value;
            applyFilters();
        }, 300);
    });
    
    // Price Slider
    priceSlider.addEventListener('input', (e) => {
        maxPrice = parseFloat(e.target.value);
        priceVal.textContent = `$${maxPrice}`;
        applyFilters();
    });
    
    // Category Buttons
    categoryButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            categoryButtons.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            activeCategory = btn.getAttribute('data-category');
            applyFilters();
        });
    });
    
    // Rating Buttons
    ratingButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            ratingButtons.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            minRating = parseFloat(btn.getAttribute('data-rating'));
            applyFilters();
        });
    });
    
    // Reset filters
    clearFiltersBtn.addEventListener('click', () => {
        searchInput.value = '';
        priceSlider.value = 1500;
        priceVal.textContent = '$1500';
        categoryButtons.forEach(b => b.classList.remove('active'));
        categoryButtons[0].classList.add('active');
        ratingButtons.forEach(b => b.classList.remove('active'));
        ratingButtons[0].classList.add('active');
        
        searchQuery = '';
        activeCategory = 'all';
        maxPrice = 1500;
        minRating = 0;
        applyFilters();
    });
}

// Forms Submission Setup
function initForms() {
    // Recommendation Form
    const recForm = document.getElementById('recommendation-form');
    recForm.addEventListener('submit', (e) => {
        e.preventDefault();
        getAIRecommendation();
    });

    // Add Review Form
    const addReviewForm = document.getElementById('add-review-form');
    addReviewForm.addEventListener('submit', (e) => {
        e.preventDefault();
        submitUserReview();
    });

    // Modal Close
    document.getElementById('modal-close').addEventListener('click', closeModal);
    window.addEventListener('click', (e) => {
        const modal = document.getElementById('analysis-modal');
        if (e.target === modal) {
            closeModal();
        }
    });

    // Clear Comparison List Button
    document.getElementById('clear-compare-btn').addEventListener('click', () => {
        comparisonIds.clear();
        localStorage.setItem('raja_compare_ids', JSON.stringify([]));
        updateComparisonBadge();
        loadComparisonStudio();
        // Refresh catalog cards comparison checkbox
        const checkboxes = document.querySelectorAll('.compare-checkbox');
        checkboxes.forEach(c => c.checked = false);
    });
}

// REST: Load Catalog Data
async function loadCatalog() {
    const productsGrid = document.getElementById('products-grid');
    productsGrid.innerHTML = `
        <div class="loading-spinner">
            <i class="fa-solid fa-circle-notch fa-spin fa-2x"></i>
            <p>Fetching latest products...</p>
        </div>
    `;
    
    try {
        const url = `/api/products?category=${activeCategory}&search=${encodeURIComponent(searchQuery)}&max_price=${maxPrice}&min_rating=${minRating}`;
        const response = await fetch(url);
        allProducts = await response.json();
        
        renderCatalog(allProducts);
    } catch (error) {
        console.error('Error loading products catalog:', error);
        productsGrid.innerHTML = `
            <div class="no-items-state">
                <i class="fa-solid fa-triangle-exclamation"></i>
                <h3>Server connection failed</h3>
                <p>Ensure the Flask backend service is running correctly.</p>
            </div>
        `;
    }
}

// Render Products Grid
function renderCatalog(products) {
    const productsGrid = document.getElementById('products-grid');
    const resultsCount = document.getElementById('results-count');
    
    if (products.length === 0) {
        resultsCount.textContent = '0 items found';
        productsGrid.innerHTML = `
            <div class="no-items-state">
                <i class="fa-solid fa-ghost"></i>
                <h3>No devices match current filters</h3>
                <p>Try searching for a different brand or adjusting your price/rating limits.</p>
            </div>
        `;
        return;
    }
    
    resultsCount.textContent = `Showing ${products.length} device${products.length > 1 ? 's' : ''}`;
    productsGrid.innerHTML = '';
    
    products.forEach(p => {
        const card = document.createElement('div');
        card.className = 'product-card glass-card';
        
        const isChecked = comparisonIds.has(p.id) ? 'checked' : '';
        const batteryDisplay = p.battery_life_hours ? `${p.battery_life_hours}h` : 'N/A';
        const performanceDisplay = p.performance_score ? `${p.performance_score}/100` : 'N/A';
        
        // Stars HTML
        let starsHtml = '';
        const fullStars = Math.floor(p.rating);
        const hasHalf = p.rating % 1 >= 0.4;
        for (let i = 1; i <= 5; i++) {
            if (i <= fullStars) {
                starsHtml += '<i class="fa-solid fa-star"></i>';
            } else if (i === fullStars + 1 && hasHalf) {
                starsHtml += '<i class="fa-solid fa-star-half-stroke"></i>';
            } else {
                starsHtml += '<i class="fa-regular fa-star"></i>';
            }
        }
        
        card.innerHTML = `
            <span class="card-header-badge">${p.category}</span>
            <label class="compare-checkbox-wrapper" onclick="event.stopPropagation();">
                <input type="checkbox" class="compare-checkbox" data-id="${p.id}" ${isChecked}> Compare
            </label>
            <div class="card-body">
                <div class="product-brand">${p.brand}</div>
                <h3 class="product-name">${p.name}</h3>
                <div class="rating-row">
                    <div class="stars">${starsHtml}</div>
                    <span class="rating-number">${p.rating.toFixed(1)}</span>
                </div>
                <div class="specs-preview">
                    <div class="spec-item">
                        <span class="spec-lbl">Performance Score:</span>
                        <span class="spec-val">${performanceDisplay}</span>
                    </div>
                    <div class="spec-item">
                        <span class="spec-lbl">Battery Life:</span>
                        <span class="spec-val">${batteryDisplay}</span>
                    </div>
                    <div class="spec-item">
                        <span class="spec-lbl">Specs Profile:</span>
                        <span class="spec-val text-muted">${Object.keys(p.specs).slice(0,2).join(', ')}...</span>
                    </div>
                </div>
                <div class="card-footer">
                    <div class="product-price">$${p.price.toFixed(2)}</div>
                    <button class="btn btn-primary btn-sm analyze-btn" data-id="${p.id}">
                        <i class="fa-solid fa-magnifying-glass-chart"></i> Analyze
                    </button>
                </div>
            </div>
        `;
        
        // Modal Trigger
        card.querySelector('.analyze-btn').addEventListener('click', (e) => {
            e.stopPropagation();
            openProductAnalysisModal(p.id);
        });
        
        // Checkbox listener
        card.querySelector('.compare-checkbox').addEventListener('change', (e) => {
            const pId = parseInt(e.target.getAttribute('data-id'));
            if (e.target.checked) {
                comparisonIds.add(pId);
            } else {
                comparisonIds.delete(pId);
            }
            localStorage.setItem('raja_compare_ids', JSON.stringify(Array.from(comparisonIds)));
            updateComparisonBadge();
        });
        
        productsGrid.appendChild(card);
    });
}

// Apply client filter values immediately
function applyFilters() {
    loadCatalog();
}

// Update Badge count
function updateComparisonBadge() {
    const badge = document.getElementById('compare-badge');
    badge.textContent = comparisonIds.size;
}

// REST: AI Recommender Submit
async function getAIRecommendation() {
    const recResults = document.getElementById('recommend-results-container');
    recResults.innerHTML = `
        <div class="loading-spinner">
            <i class="fa-solid fa-circle-notch fa-spin fa-2x"></i>
            <p>Analyzing matching parameters & running recommendation models...</p>
        </div>
    `;
    
    const category = document.getElementById('rec-category').value;
    const maxBudget = parseFloat(document.getElementById('rec-price').value);
    const priority = document.querySelector('input[name="rec-priority"]:checked').value;
    const brand = document.getElementById('rec-brand').value.trim();
    
    try {
        const response = await fetch('/api/recommend', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                category: category,
                max_price: maxBudget,
                priority: priority,
                brand_preference: brand || null
            })
        });
        
        const recommendations = await response.json();
        renderRecommendations(recommendations);
    } catch (error) {
        console.error('Error fetching recommendations:', error);
        recResults.innerHTML = `
            <div class="no-results glass-card">
                <i class="fa-solid fa-triangle-exclamation text-red"></i>
                <h3>Recommendation query failed</h3>
                <p>Ensure the local backend microservices are accessible.</p>
            </div>
        `;
    }
}

// Render Recommendations list
function renderRecommendations(recs) {
    const recResults = document.getElementById('recommend-results-container');
    
    if (recs.length === 0) {
        recResults.innerHTML = `
            <div class="no-results glass-card">
                <i class="fa-solid fa-triangle-exclamation"></i>
                <h3>No suitable products found</h3>
                <p>We couldn't find any products in this budget. Try expanding your price limit or changing parameters.</p>
            </div>
        `;
        return;
    }
    
    recResults.innerHTML = '<h3 class="section-title"><i class="fa-solid fa-award"></i> AI Recommendations Ranked</h3>';
    
    recs.forEach((rec, idx) => {
        const item = rec.product;
        const score = rec.recommendation_score;
        const valScore = rec.value_for_money_score;
        const card = document.createElement('div');
        card.className = 'rec-prod-card glass-card';
        
        card.innerHTML = `
            <div class="rec-rank-circle">
                <span class="rec-rank-lbl">Rank</span>
                <span class="rec-rank-val">#${idx + 1}</span>
            </div>
            <div class="rec-details-col">
                <span class="rec-brand-row">${item.brand} &bull; ${item.category}</span>
                <h3 class="rec-name-row">${item.name}</h3>
                <div class="rec-reason"><i class="fa-solid fa-lightbulb"></i> ${rec.match_reason}</div>
                <div class="match-score-bar-wrapper">
                    <div class="match-score-lbl">
                        <span>AI Recommendation Match Score</span>
                        <span class="score-pct">${score}%</span>
                    </div>
                    <div class="match-score-bar">
                        <div class="match-score-fill" style="width: ${score}%"></div>
                    </div>
                </div>
            </div>
            <div class="rec-actions-col">
                <div class="rec-price-val">$${item.price.toFixed(2)}</div>
                <button class="btn btn-secondary btn-sm value-metric w-full" disabled>
                    Value Score: ${valScore}/100
                </button>
                <button class="btn btn-primary btn-sm analyze-recommend-btn w-full" data-id="${item.id}">
                    <i class="fa-solid fa-magnifying-glass-chart"></i> View Analytics
                </button>
            </div>
        `;
        
        card.querySelector('.analyze-recommend-btn').addEventListener('click', () => {
            openProductAnalysisModal(item.id);
        });
        
        recResults.appendChild(card);
    });
}

// REST: Product Comparison Studio
async function loadComparisonStudio() {
    const compareContent = document.getElementById('compare-content');
    
    if (comparisonIds.size === 0) {
        compareContent.innerHTML = `
            <div class="empty-compare-state">
                <i class="fa-solid fa-code-compare empty-icon"></i>
                <h3>No Products Checked for Comparison</h3>
                <p>Go back to the <strong>Store</strong>, check "Compare" on 2 or more devices, and return here to compare specs side-by-side.</p>
            </div>
        `;
        return;
    }
    
    compareContent.innerHTML = `
        <div class="loading-spinner">
            <i class="fa-solid fa-circle-notch fa-spin fa-2x"></i>
            <p>Compiling specs matrix and computing comparison models...</p>
        </div>
    `;
    
    try {
        const idsArray = Array.from(comparisonIds).join(',');
        const response = await fetch(`/api/compare?ids=${idsArray}`);
        const products = await response.json();
        
        if (products.length === 0) {
            compareContent.innerHTML = `
                <div class="empty-compare-state">
                    <h3>No products found</h3>
                </div>
            `;
            return;
        }
        
        renderCompareMatrix(products);
    } catch (error) {
        console.error('Error fetching comparison details:', error);
        compareContent.innerHTML = `
            <div class="empty-compare-state">
                <i class="fa-solid fa-triangle-exclamation text-red"></i>
                <h3>Failed to load comparison list</h3>
            </div>
        `;
    }
}

// Render Comparison Matrix
function renderCompareMatrix(products) {
    const compareContent = document.getElementById('compare-content');
    
    // Extract all unique specs keys across all compared products
    const specsKeys = new Set();
    products.forEach(p => {
        Object.keys(p.specs).forEach(k => specsKeys.add(k));
    });
    const specsList = Array.from(specsKeys);
    
    // Evaluate winners for metrics
    // Winner: lowest price, highest rating, highest performance, highest battery
    const lowestPrice = Math.min(...products.map(p => p.price));
    const highestRating = Math.max(...products.map(p => p.rating));
    const highestPerf = Math.max(...products.map(p => p.performance_score || 0));
    
    // Avoid smartwatch vs smartphone battery confusion, but simple max battery is fine
    const validBatteries = products.map(p => p.battery_life_hours || 0);
    const highestBattery = validBatteries.length > 0 ? Math.max(...validBatteries) : 0;
    
    // Calculate best score column
    const scores = products.map(p => {
        let sc = 0;
        if (p.price === lowestPrice) sc++;
        if (p.rating === highestRating) sc++;
        if (p.performance_score === highestPerf) sc++;
        if (p.battery_life_hours === highestBattery && p.battery_life_hours > 0) sc++;
        return sc;
    });
    
    const maxScore = Math.max(...scores);
    const winningIndex = maxScore > 0 ? scores.indexOf(maxScore) : -1;
    
    let matrixHtml = `<table class="compare-matrix"><thead><tr><th class="compare-feature-name">Parameters</th>`;
    
    products.forEach((p, idx) => {
        const isWinner = idx === winningIndex;
        const winnerBadge = isWinner ? '<span class="best-badge-highlight"><i class="fa-solid fa-crown"></i> AI Choice</span>' : '';
        const winnerClass = isWinner ? 'winner-highlight-cell winner-column-border' : '';
        
        matrixHtml += `
            <th class="${winnerClass}">
                <div class="compare-product-header">
                    <div class="comp-brand">${p.brand} ${winnerBadge}</div>
                    <div class="comp-name">${p.name}</div>
                    <div class="comp-price">$${p.price.toFixed(2)}</div>
                </div>
            </th>
        `;
    });
    matrixHtml += '</tr></thead><tbody>';
    
    // Add Rating row
    matrixHtml += '<tr><td class="compare-feature-name">User Rating</td>';
    products.forEach((p, idx) => {
        const isBest = p.rating === highestRating;
        const isWinner = idx === winningIndex;
        const bestBadge = isBest ? ' <i class="fa-solid fa-circle-check text-green"></i>' : '';
        const winnerClass = isWinner ? 'winner-highlight-cell winner-column-border' : '';
        matrixHtml += `<td class="${winnerClass}"><strong>${p.rating.toFixed(1)} / 5.0</strong>${bestBadge}</td>`;
    });
    matrixHtml += '</tr>';
    
    // Add Performance row
    matrixHtml += '<tr><td class="compare-feature-name">Performance Score</td>';
    products.forEach((p, idx) => {
        const isBest = p.performance_score === highestPerf;
        const isWinner = idx === winningIndex;
        const bestBadge = isBest ? ' <i class="fa-solid fa-circle-check text-green"></i>' : '';
        const perfVal = p.performance_score ? `${p.performance_score}/100` : 'N/A';
        const winnerClass = isWinner ? 'winner-highlight-cell winner-column-border' : '';
        matrixHtml += `<td class="${winnerClass}"><strong>${perfVal}</strong>${bestBadge}</td>`;
    });
    matrixHtml += '</tr>';
    
    // Add Battery row
    matrixHtml += '<tr><td class="compare-feature-name">Battery Life</td>';
    products.forEach((p, idx) => {
        const isBest = p.battery_life_hours === highestBattery && p.battery_life_hours > 0;
        const isWinner = idx === winningIndex;
        const bestBadge = isBest ? ' <i class="fa-solid fa-circle-check text-green"></i>' : '';
        const batteryVal = p.battery_life_hours ? `${p.battery_life_hours} hrs` : 'N/A';
        const winnerClass = isWinner ? 'winner-highlight-cell winner-column-border' : '';
        matrixHtml += `<td class="${winnerClass}"><strong>${batteryVal}</strong>${bestBadge}</td>`;
    });
    matrixHtml += '</tr>';
    
    // Dynamic specifications list rows
    specsList.forEach(key => {
        matrixHtml += `<tr><td class="compare-feature-name">${key}</td>`;
        products.forEach((p, idx) => {
            const isWinner = idx === winningIndex;
            const val = p.specs[key] || '<span class="text-muted">Not Specified</span>';
            const winnerClass = isWinner ? 'winner-highlight-cell winner-column-border' : '';
            matrixHtml += `<td class="${winnerClass}">${val}</td>`;
        });
        matrixHtml += '</tr>';
    });
    
    // Actions row
    matrixHtml += '<tr><td class="compare-feature-name">Actions</td>';
    products.forEach((p, idx) => {
        const isWinner = idx === winningIndex;
        const winnerClass = isWinner ? 'winner-highlight-cell winner-column-border' : '';
        matrixHtml += `
            <td class="${winnerClass}">
                <button class="btn btn-secondary btn-sm compare-modal-btn w-full" data-id="${p.id}">
                    View Analytics
                </button>
            </td>
        `;
    });
    matrixHtml += '</tr></tbody></table>';
    
    compareContent.innerHTML = matrixHtml;
    
    // Bind click events on comparison action buttons
    compareContent.querySelectorAll('.compare-modal-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const pId = parseInt(btn.getAttribute('data-id'));
            openProductAnalysisModal(pId);
        });
    });
}

// REST: Load Analytics Dashboard
async function loadAnalyticsDashboard() {
    try {
        const response = await fetch('/api/analytics');
        const data = await response.json();
        
        // 1. KPI Updates
        document.getElementById('stat-total-sales').textContent = data.total_sales_units.toLocaleString();
        document.getElementById('stat-total-revenue').textContent = `$${data.total_revenue.toLocaleString()}`;
        document.getElementById('stat-sentiment-pct').textContent = `${data.overall_sentiment_positive_pct}%`;
        document.getElementById('stat-total-reviews').textContent = data.total_reviews.toLocaleString();
        
        // 2. Python Matplotlib Charts (add timestamp queries to bust caching)
        const ts = Date.now();
        document.getElementById('matplotlib-perf-chart').src = `${data.matplotlib_charts.performance}?t=${ts}`;
        document.getElementById('matplotlib-sales-chart').src = `${data.matplotlib_charts.sales_trends}?t=${ts}`;
        
        // 3. Render Chart.js dynamic dashboard charts
        renderChartjsRevenuePie(data.category_summary);
        renderChartjsEfficiencyScatter(data.category_summary);
        
        // 4. Fill analytics table
        const tbody = document.getElementById('analytics-table-body');
        tbody.innerHTML = '';
        data.category_summary.forEach(c => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td><strong>${c.category.charAt(0).toUpperCase() + c.category.slice(1)}s</strong></td>
                <td>${c.product_count}</td>
                <td>$${c.average_price.toFixed(2)}</td>
                <td>${c.average_rating.toFixed(1)} <i class="fa-solid fa-star text-gold text-xs"></i></td>
                <td>${c.average_performance}/100</td>
                <td>${c.total_units_sold.toLocaleString()} units</td>
                <td><strong>$${c.total_revenue.toLocaleString()}</strong></td>
            `;
            tbody.appendChild(tr);
        });
        
    } catch (error) {
        console.error('Error fetching analytics details:', error);
    }
}

// Chart.js: Revenue Pie Chart
function renderChartjsRevenuePie(categorySummary) {
    const ctx = document.getElementById('chartjs-revenue-pie').getContext('2d');
    
    if (revenuePieChart) {
        revenuePieChart.destroy();
    }
    
    const labels = categorySummary.map(c => c.category.toUpperCase());
    const revenues = categorySummary.map(c => c.total_revenue);
    
    revenuePieChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: labels,
            datasets: [{
                data: revenues,
                backgroundColor: ['#6366f1', '#10b981', '#f59e0b', '#f43f5e', '#a855f7'],
                borderWidth: 1,
                borderColor: 'rgba(255, 255, 255, 0.1)'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        color: '#94a3b8',
                        font: { family: 'Inter', size: 11 }
                    }
                }
            }
        }
    });
}

// Chart.js: Category Performance efficiency scatter plot
function renderChartjsEfficiencyScatter(categorySummary) {
    const ctx = document.getElementById('chartjs-efficiency-scatter').getContext('2d');
    
    if (efficiencyScatterChart) {
        efficiencyScatterChart.destroy();
    }
    
    const datasets = categorySummary.map((c, i) => {
        const colors = ['#6366f1', '#10b981', '#f59e0b', '#f43f5e', '#a855f7'];
        return {
            label: c.category.toUpperCase(),
            data: [{
                x: c.average_price,
                y: c.average_performance,
                r: Math.max(6, c.total_units_sold / 50) // size maps to units sold
            }],
            backgroundColor: colors[i % colors.length] + 'aa',
            borderColor: colors[i % colors.length],
            borderWidth: 2
        };
    });
    
    efficiencyScatterChart = new Chart(ctx, {
        type: 'bubble',
        data: { datasets: datasets },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                x: {
                    title: { display: true, text: 'Average Price (USD)', color: '#94a3b8' },
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    ticks: { color: '#94a3b8' }
                },
                y: {
                    title: { display: true, text: 'Average Performance Score (1-100)', color: '#94a3b8' },
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    ticks: { color: '#94a3b8' }
                }
            },
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: { color: '#94a3b8', boxWidth: 10 }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return `${context.dataset.label}: Price $${context.raw.x.toFixed(2)}, Perf ${context.raw.y}/100`;
                        }
                    }
                }
            }
        }
    });
}

// REST: Open Details/Analysis Modal
async function openProductAnalysisModal(productId) {
    const modal = document.getElementById('analysis-modal');
    modal.classList.add('active');
    
    // Clear out form inputs
    document.getElementById('review-product-id').value = productId;
    document.getElementById('review-name').value = '';
    document.getElementById('review-text').value = '';
    
    // Loading skeleton inside modal
    document.getElementById('modal-specs-list').innerHTML = '<li>Loading spec parameters...</li>';
    document.getElementById('modal-reviews-list').innerHTML = '<li>Loading sentiment reviews...</li>';
    
    try {
        const response = await fetch(`/api/products/${productId}`);
        const data = await response.json();
        
        const p = data.product;
        const reviews = data.reviews;
        const sentiment = data.sentiment_summary;
        const forecast = data.sales_forecast;
        
        // Setup text labels
        document.getElementById('modal-category').textContent = p.category;
        document.getElementById('modal-product-name').textContent = p.name;
        document.getElementById('modal-brand').textContent = p.brand;
        document.getElementById('modal-price').textContent = `$${p.price.toFixed(2)}`;
        
        document.getElementById('modal-metric-battery').textContent = p.battery_life_hours ? `${p.battery_life_hours}h` : 'N/A';
        document.getElementById('modal-metric-perf').textContent = p.performance_score ? `${p.performance_score}/100` : 'N/A';
        document.getElementById('modal-metric-rating').textContent = `${p.rating.toFixed(1)} / 5`;
        
        // Render specs list
        const specsList = document.getElementById('modal-specs-list');
        specsList.innerHTML = '';
        Object.entries(p.specs).forEach(([k, v]) => {
            const li = document.createElement('li');
            li.innerHTML = `<span class="spec-lbl">${k}:</span> <span class="spec-val">${v}</span>`;
            specsList.appendChild(li);
        });
        
        // Render review text cards
        renderModalReviews(reviews);
        
        // Render Sentiment scores text
        document.getElementById('modal-sent-pos').textContent = `${sentiment.positive_pct}%`;
        document.getElementById('modal-sent-neu').textContent = `${sentiment.neutral_pct}%`;
        document.getElementById('modal-sent-neg').textContent = `${sentiment.negative_pct}%`;
        document.getElementById('modal-sent-score').textContent = sentiment.average_score.toFixed(2);
        
        // Donut Sentiment Chart
        renderModalSentimentDonut(sentiment);
        
        // Regression Sales prediction line chart
        renderModalSalesForecastLine(forecast);
        
    } catch (error) {
        console.error('Error loading product details in modal:', error);
    }
}

// Render Modal Reviews list
function renderModalReviews(reviews) {
    const container = document.getElementById('modal-reviews-list');
    
    if (reviews.length === 0) {
        container.innerHTML = '<div class="text-muted text-sm text-center padding-2">No customer reviews yet. Add your review below.</div>';
        return;
    }
    
    container.innerHTML = '';
    reviews.forEach(r => {
        const item = document.createElement('div');
        item.className = 'review-item';
        
        let labelClass = 'neutral';
        if (r.sentiment_label === 'positive') labelClass = 'positive';
        if (r.sentiment_label === 'negative') labelClass = 'negative';
        
        item.innerHTML = `
            <div class="review-meta">
                <span class="review-author">${r.reviewer_name}</span>
                <span class="sentiment-badge ${labelClass}">${r.sentiment_label}</span>
            </div>
            <p class="review-text">${r.review_text}</p>
        `;
        container.appendChild(item);
    });
}

// Sentiment Donut Chart
function renderModalSentimentDonut(sentiment) {
    const ctx = document.getElementById('modal-sentiment-chart').getContext('2d');
    
    if (modalSentimentChart) {
        modalSentimentChart.destroy();
    }
    
    modalSentimentChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['Positive', 'Neutral', 'Negative'],
            datasets: [{
                data: [sentiment.positive_pct, sentiment.neutral_pct, sentiment.negative_pct],
                backgroundColor: ['#10b981', '#64748b', '#f43f5e'],
                borderWidth: 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false }
            },
            cutout: '65%'
        }
    });
}

// Regression Sales Trend Line Chart (Past history vs future predicted regression)
function renderModalSalesForecastLine(forecastData) {
    const ctx = document.getElementById('modal-sales-forecast-chart').getContext('2d');
    
    if (modalSalesForecastChart) {
        modalSalesForecastChart.destroy();
    }
    
    if (!forecastData || forecastData.history.length === 0) {
        document.getElementById('modal-regression-info').textContent = 'Insufficient historical sales to run ML models.';
        return;
    }
    
    const history = forecastData.history;
    const forecast = forecastData.forecast;
    
    // Labels array
    const labels = [...history.map(h => h.month), ...forecast.map(f => f.month)];
    
    // Dataset values (history has values and null forecast; forecast has null history and predicted values)
    const historyDatasetValues = [...history.map(h => h.units_sold), ...Array(forecast.length).fill(null)];
    
    // Bridge the gap so the line is continuous: last historical value is also the first coordinate in forecast dataset
    const lastHistoricalVal = history[history.length - 1].units_sold;
    const forecastDatasetValues = [...Array(history.length - 1).fill(null), lastHistoricalVal, ...forecast.map(f => f.predicted_units)];
    
    // Update stats label
    const trendText = forecastData.trend_slope > 0 ? 'Growing trend' : 'Declining trend';
    document.getElementById('modal-regression-info').innerHTML = `
        <i class="fa-solid fa-bolt text-indigo"></i> ML Forecast: <strong>${trendText}</strong> 
        &bull; Slope: ${forecastData.trend_slope.toFixed(2)} units/mo 
        &bull; R² Accuracy: ${(forecastData.r_squared * 100).toFixed(1)}%
    `;
    
    modalSalesForecastChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Historical Sales',
                    data: historyDatasetValues,
                    borderColor: '#94a3b8',
                    backgroundColor: 'rgba(148, 163, 184, 0.1)',
                    borderWidth: 2.5,
                    tension: 0.2,
                    fill: true
                },
                {
                    label: '6-Month Forecast',
                    data: forecastDatasetValues,
                    borderColor: '#8b5cf6',
                    backgroundColor: 'rgba(139, 92, 246, 0.05)',
                    borderWidth: 2.5,
                    borderDash: [5, 5],
                    pointStyle: 'rectRot',
                    pointRadius: 6,
                    tension: 0.2,
                    fill: false
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                x: {
                    grid: { display: false },
                    ticks: { color: '#94a3b8', font: { size: 9 }, maxRotation: 45, minRotation: 45 }
                },
                y: {
                    grid: { color: 'rgba(255,255,255,0.03)' },
                    ticks: { color: '#94a3b8', font: { size: 9 } }
                }
            },
            plugins: {
                legend: {
                    position: 'top',
                    labels: { color: '#94a3b8', font: { size: 10 } }
                }
            }
        }
    });
}

// REST: Submit review
async function submitUserReview() {
    const product_id = parseInt(document.getElementById('review-product-id').value);
    const name = document.getElementById('review-name').value.trim();
    const text = document.getElementById('review-text').value.trim();
    
    if (!name || !text) return;
    
    try {
        const response = await fetch('/api/add-review', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                product_id: product_id,
                reviewer_name: name,
                review_text: text
            })
        });
        
        const result = await response.json();
        
        // Reload modal components
        openProductAnalysisModal(product_id);
        
        // Refresh catalog in background
        loadCatalog();
        
    } catch (error) {
        console.error('Error submitting review:', error);
    }
}

function closeModal() {
    const modal = document.getElementById('analysis-modal');
    modal.classList.remove('active');
}
