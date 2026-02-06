// API Configuration
const API_BASE = 'http://localhost:3000/api';

// API Helper Functions
const api = {
    // Health check
    async health() {
        try {
            const res = await fetch(`${API_BASE}/health`);
            return res.ok;
        } catch {
            return false;
        }
    },

    // Tasks
    async getTasks(date = null) {
        const url = date ? `${API_BASE}/tasks?date=${date}` : `${API_BASE}/tasks`;
        const res = await fetch(url);
        return res.json();
    },

    async getTasksInRange(startDate, endDate) {
        const res = await fetch(`${API_BASE}/tasks?startDate=${startDate}&endDate=${endDate}`);
        return res.json();
    },

    async createTask(task) {
        const res = await fetch(`${API_BASE}/tasks`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(task)
        });
        return res.json();
    },

    async updateTask(id, task) {
        const res = await fetch(`${API_BASE}/tasks/${id}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(task)
        });
        return res.json();
    },

    async deleteTask(id) {
        const res = await fetch(`${API_BASE}/tasks/${id}`, { method: 'DELETE' });
        return res.json();
    },

    async getTaskStats(period = 'daily', date = null) {
        let url = `${API_BASE}/tasks/stats/aggregate`;
        if (date) url += `?date=${date}`;
        const res = await fetch(url);
        return res.json();
    },

    // Categories
    async getCategories() {
        const res = await fetch(`${API_BASE}/categories`);
        return res.json();
    },

    async createCategory(category) {
        const res = await fetch(`${API_BASE}/categories`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(category)
        });
        return res.json();
    },

    // Goals
    async getGoals() {
        const res = await fetch(`${API_BASE}/goals`);
        return res.json();
    },

    async createGoal(goal) {
        const res = await fetch(`${API_BASE}/goals`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(goal)
        });
        return res.json();
    },

    async deleteGoal(id) {
        const res = await fetch(`${API_BASE}/goals/${id}`, { method: 'DELETE' });
        return res.json();
    },

    // AI
    async categorize(description) {
        const res = await fetch(`${API_BASE}/ai/categorize`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ description })
        });
        return res.json();
    },

    async chat(message) {
        const res = await fetch(`${API_BASE}/ai/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message })
        });
        return res.json();
    },

    async getProgress(period) {
        const res = await fetch(`${API_BASE}/ai/progress/${period}`);
        return res.json();
    }
};

// Export for use in popup.js
window.api = api;
