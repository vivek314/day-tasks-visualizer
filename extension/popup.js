// ===== State =====
let currentDate = new Date();
let categories = [];
let histogramChart = null;

// ===== Initialization =====
document.addEventListener('DOMContentLoaded', async () => {
    await checkConnection();
    await loadCategories();
    updateDateDisplay();
    await loadTasks();
    setupEventListeners();
    setupTabs();
});

// ===== Connection Check =====
async function checkConnection() {
    const statusEl = document.getElementById('connectionStatus');
    const isConnected = await api.health();

    if (isConnected) {
        statusEl.textContent = '● Connected';
        statusEl.classList.remove('disconnected');
    } else {
        statusEl.textContent = '● Disconnected';
        statusEl.classList.add('disconnected');
    }
}

// ===== Date Navigation =====
function updateDateDisplay() {
    const dateEl = document.getElementById('currentDate');
    const options = { weekday: 'short', month: 'short', day: 'numeric' };
    dateEl.textContent = currentDate.toLocaleDateString('en-US', options);
}

function formatDate(date) {
    return date.toISOString().split('T')[0];
}

function navigateDay(delta) {
    currentDate.setDate(currentDate.getDate() + delta);
    updateDateDisplay();
    loadTasks();
}

// ===== Categories =====
async function loadCategories() {
    try {
        categories = await api.getCategories();
        populateCategorySelects();
    } catch (err) {
        console.error('Failed to load categories:', err);
    }
}

function populateCategorySelects() {
    const selects = ['category', 'goalCategory'];

    selects.forEach(id => {
        const select = document.getElementById(id);
        if (!select) return;

        // Keep first option
        const firstOption = select.options[0];
        select.innerHTML = '';
        select.appendChild(firstOption);

        categories.forEach(cat => {
            const option = document.createElement('option');
            option.value = cat.id;
            option.textContent = cat.name;
            option.style.color = cat.color;
            select.appendChild(option);
        });
    });
}

// ===== Tasks =====
async function loadTasks() {
    const taskList = document.getElementById('taskList');
    const summary = document.getElementById('dailySummary');

    try {
        const tasks = await api.getTasks(formatDate(currentDate));

        if (tasks.length === 0) {
            taskList.innerHTML = `
        <div class="empty-state">
          <span class="empty-icon">📝</span>
          <p>No tasks logged yet today</p>
        </div>
      `;
            summary.classList.add('hidden');
            return;
        }

        // Calculate total time
        let totalMinutes = 0;
        tasks.forEach(task => {
            const [startH, startM] = task.start_time.split(':').map(Number);
            const [endH, endM] = task.end_time.split(':').map(Number);
            totalMinutes += (endH * 60 + endM) - (startH * 60 + startM);
        });

        // Render tasks
        taskList.innerHTML = tasks.map(task => {
            const cat = categories.find(c => c.id === task.category_id);
            const color = cat?.color || '#64748b';
            const categoryName = cat?.name || task.ai_suggested_category || 'Uncategorized';

            return `
        <div class="task-item" data-id="${task.id}">
          <div class="task-color" style="background: ${color}"></div>
          <div class="task-info">
            <div class="task-description">${escapeHtml(task.description)}</div>
            <div class="task-meta">
              <span>🕐 ${task.start_time} - ${task.end_time}</span>
              <span class="task-category" style="border-left: 3px solid ${color}">${categoryName}</span>
            </div>
          </div>
          <div class="task-actions">
            <button class="task-btn delete" onclick="deleteTask('${task.id}')" title="Delete">🗑️</button>
          </div>
        </div>
      `;
        }).join('');

        // Update summary
        const hours = Math.floor(totalMinutes / 60);
        const mins = totalMinutes % 60;
        document.getElementById('totalHours').textContent = mins > 0 ? `${hours}h ${mins}m` : `${hours}h`;
        summary.classList.remove('hidden');

    } catch (err) {
        console.error('Failed to load tasks:', err);
        taskList.innerHTML = '<div class="empty-state"><p>Failed to load tasks</p></div>';
    }
}

async function deleteTask(id) {
    try {
        await api.deleteTask(id);
        loadTasks();
    } catch (err) {
        console.error('Failed to delete task:', err);
    }
}

// ===== Task Form =====
async function handleTaskSubmit(e) {
    e.preventDefault();

    const startTime = document.getElementById('startTime').value;
    const endTime = document.getElementById('endTime').value;
    const description = document.getElementById('description').value;
    let categoryId = document.getElementById('category').value;

    // Auto-categorize if no category selected
    let aiSuggested = null;
    if (!categoryId) {
        try {
            const result = await api.categorize(description);
            aiSuggested = result.category;
            // Find category ID by name
            const cat = categories.find(c => c.name === result.category);
            if (cat) categoryId = cat.id;
        } catch (err) {
            console.error('Auto-categorization failed:', err);
        }
    }

    try {
        await api.createTask({
            date: formatDate(currentDate),
            start_time: startTime,
            end_time: endTime,
            description,
            category_id: categoryId || null,
            ai_suggested_category: aiSuggested
        });

        // Reset form
        e.target.reset();
        loadTasks();
    } catch (err) {
        console.error('Failed to create task:', err);
    }
}

// ===== Histogram =====
async function loadHistogram() {
    const period = document.getElementById('histogramPeriod').value;
    const legend = document.getElementById('histogramLegend');

    try {
        const progress = await api.getProgress(period);
        const stats = progress.categories || [];

        // Destroy existing chart
        if (histogramChart) {
            histogramChart.destroy();
        }

        const ctx = document.getElementById('histogramChart').getContext('2d');

        histogramChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: stats.map(s => s.category || 'Uncategorized'),
                datasets: [{
                    label: 'Hours',
                    data: stats.map(s => Math.round((s.total_minutes || 0) / 60 * 10) / 10),
                    backgroundColor: stats.map(s => s.color || '#64748b'),
                    borderRadius: 6,
                    borderSkipped: false
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        grid: { color: 'rgba(255,255,255,0.1)' },
                        ticks: { color: '#a0a0b8' }
                    },
                    x: {
                        grid: { display: false },
                        ticks: { color: '#a0a0b8' }
                    }
                }
            }
        });

        // Update legend
        legend.innerHTML = stats.map(s => `
      <div class="legend-item">
        <div class="legend-color" style="background: ${s.color || '#64748b'}"></div>
        <span>${s.category}: ${Math.round((s.total_minutes || 0) / 60 * 10) / 10}h</span>
      </div>
    `).join('');

    } catch (err) {
        console.error('Failed to load histogram:', err);
    }
}

// ===== Timeline =====
function loadTimeline() {
    const body = document.getElementById('timelineBody');
    const labels = document.getElementById('hourLabels');

    // Generate hour labels (6 AM to 11 PM)
    const hours = [];
    for (let i = 6; i <= 23; i++) {
        hours.push(i < 12 ? `${i}AM` : i === 12 ? '12PM' : `${i - 12}PM`);
    }
    labels.innerHTML = hours.map(h => `<span>${h}</span>`).join('');

    // Load tasks and render
    api.getTasks(formatDate(currentDate)).then(tasks => {
        // Create grid
        let html = '<div class="timeline-grid">';
        for (let i = 0; i < 18; i++) {
            html += '<div class="timeline-hour"></div>';
        }
        html += '</div>';

        // Add task blocks
        tasks.forEach(task => {
            const [startH, startM] = task.start_time.split(':').map(Number);
            const [endH, endM] = task.end_time.split(':').map(Number);

            const startMinutes = startH * 60 + startM;
            const endMinutes = endH * 60 + endM;
            const dayStart = 6 * 60; // 6 AM
            const dayEnd = 24 * 60; // Midnight

            const top = Math.max(0, ((startMinutes - dayStart) / (dayEnd - dayStart)) * 100);
            const height = Math.min(100 - top, ((endMinutes - startMinutes) / (dayEnd - dayStart)) * 100);

            const cat = categories.find(c => c.id === task.category_id);
            const color = cat?.color || '#64748b';

            html += `
        <div class="timeline-task" style="
          top: ${top}%;
          height: ${height}%;
          background: ${color};
        " title="${task.start_time} - ${task.end_time}: ${task.description}">
          ${escapeHtml(task.description)}
        </div>
      `;
        });

        body.innerHTML = html;
    });
}

// ===== Chat =====
async function handleChatSubmit(e) {
    e.preventDefault();

    const input = document.getElementById('chatInput');
    const messages = document.getElementById('chatMessages');
    const message = input.value.trim();

    if (!message) return;

    // Add user message
    messages.innerHTML += `
    <div class="chat-message user">
      <div class="message-content">${escapeHtml(message)}</div>
    </div>
  `;

    input.value = '';
    messages.scrollTop = messages.scrollHeight;

    // Add loading indicator
    const loadingId = 'loading-' + Date.now();
    messages.innerHTML += `
    <div class="chat-message assistant loading" id="${loadingId}">
      <div class="message-content">Thinking...</div>
    </div>
  `;
    messages.scrollTop = messages.scrollHeight;

    try {
        const response = await api.chat(message);
        document.getElementById(loadingId).remove();

        messages.innerHTML += `
      <div class="chat-message assistant">
        <div class="message-content">${escapeHtml(response.reply || response.error || 'No response')}</div>
      </div>
    `;
        messages.scrollTop = messages.scrollHeight;
    } catch (err) {
        document.getElementById(loadingId).remove();
        messages.innerHTML += `
      <div class="chat-message assistant">
        <div class="message-content">Sorry, I couldn't process that. Make sure the backend is running with GROQ_API_KEY set.</div>
      </div>
    `;
    }
}

// ===== Goals =====
async function loadGoals() {
    const list = document.getElementById('goalsList');

    try {
        const goals = await api.getGoals();

        if (goals.length === 0) {
            list.innerHTML = '<div class="empty-state"><p>No goals set yet</p></div>';
            return;
        }

        // Get progress for comparison
        const progress = await api.getProgress('weekly');

        list.innerHTML = goals.map(goal => {
            const stat = progress.categories?.find(c => c.category === goal.category_name);
            const actual = stat?.total_minutes || 0;
            const percent = Math.min(100, Math.round((actual / goal.target_minutes) * 100));
            const cat = categories.find(c => c.id === goal.category_id);
            const color = cat?.color || '#6366f1';

            return `
        <div class="goal-item">
          <div class="goal-title">${escapeHtml(goal.title)}</div>
          <div class="goal-progress">
            <div class="goal-progress-bar" style="width: ${percent}%; background: ${color}"></div>
          </div>
          <div class="goal-meta">
            <span>${Math.round(actual)} / ${goal.target_minutes} min</span>
            <span>${percent}% - ${goal.period}</span>
          </div>
        </div>
      `;
        }).join('');

    } catch (err) {
        console.error('Failed to load goals:', err);
    }
}

async function handleGoalSubmit(e) {
    e.preventDefault();

    try {
        await api.createGoal({
            title: document.getElementById('goalTitle').value,
            category_id: document.getElementById('goalCategory').value || null,
            target_minutes: parseInt(document.getElementById('goalMinutes').value),
            period: document.getElementById('goalPeriod').value
        });

        e.target.reset();
        document.getElementById('goalForm').classList.add('hidden');
        loadGoals();
    } catch (err) {
        console.error('Failed to create goal:', err);
    }
}

async function loadProgress(period) {
    const view = document.getElementById('progressView');

    try {
        const progress = await api.getProgress(period);

        view.innerHTML = `
      <div style="text-align: center; margin-bottom: 12px;">
        <div style="font-size: 24px; font-weight: bold;">${progress.total_hours}h</div>
        <div style="font-size: 12px; color: var(--text-muted);">Total ${period} time</div>
      </div>
      <div style="display: flex; flex-direction: column; gap: 8px;">
        ${(progress.categories || []).map(c => `
          <div style="display: flex; align-items: center; gap: 8px;">
            <div style="width: 12px; height: 12px; border-radius: 3px; background: ${c.color}"></div>
            <span style="flex: 1;">${c.category}</span>
            <span style="color: var(--text-muted);">${Math.round((c.total_minutes || 0) / 60 * 10) / 10}h</span>
          </div>
        `).join('')}
      </div>
    `;
    } catch (err) {
        view.innerHTML = '<p>Failed to load progress</p>';
    }
}

// ===== Event Listeners =====
function setupEventListeners() {
    // Date navigation
    document.getElementById('prevDay').addEventListener('click', () => navigateDay(-1));
    document.getElementById('nextDay').addEventListener('click', () => navigateDay(1));

    // Task form
    document.getElementById('taskForm').addEventListener('submit', handleTaskSubmit);

    // Histogram period change
    document.getElementById('histogramPeriod').addEventListener('change', loadHistogram);

    // Chat
    document.getElementById('chatForm').addEventListener('submit', handleChatSubmit);

    // Quick chat buttons
    document.querySelectorAll('.quick-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.getElementById('chatInput').value = btn.dataset.message;
            document.getElementById('chatForm').dispatchEvent(new Event('submit'));
        });
    });

    // Goals
    document.getElementById('addGoalBtn').addEventListener('click', () => {
        document.getElementById('goalForm').classList.remove('hidden');
    });
    document.getElementById('cancelGoal').addEventListener('click', () => {
        document.getElementById('goalForm').classList.add('hidden');
    });
    document.getElementById('goalForm').addEventListener('submit', handleGoalSubmit);

    // Progress period toggle
    document.querySelectorAll('.progress-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.progress-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            loadProgress(btn.dataset.period);
        });
    });
}

// ===== Tabs =====
function setupTabs() {
    const tabs = document.querySelectorAll('.tab');
    const contents = document.querySelectorAll('.tab-content');

    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            // Update active tab
            tabs.forEach(t => t.classList.remove('active'));
            tab.classList.add('active');

            // Show corresponding content
            const tabId = tab.dataset.tab;
            contents.forEach(c => c.classList.remove('active'));
            document.getElementById(`${tabId}-tab`).classList.add('active');

            // Load tab-specific data
            switch (tabId) {
                case 'histogram':
                    loadHistogram();
                    break;
                case 'timeline':
                    loadTimeline();
                    break;
                case 'goals':
                    loadGoals();
                    loadProgress('daily');
                    break;
            }
        });
    });
}

// ===== Utilities =====
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Make deleteTask available globally
window.deleteTask = deleteTask;
