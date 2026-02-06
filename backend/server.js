const express = require('express');
const cors = require('cors');
const initSqlJs = require('sql.js');
const { v4: uuidv4 } = require('uuid');
const path = require('path');
const fs = require('fs');

const app = express();
const PORT = process.env.PORT || 3000;

// Middleware
app.use(cors());
app.use(express.json());

// Database setup
const dbPath = path.join(__dirname, 'db', 'database.sqlite');
let db;

async function initDatabase() {
  const SQL = await initSqlJs();

  // Load existing database or create new
  if (fs.existsSync(dbPath)) {
    const fileBuffer = fs.readFileSync(dbPath);
    db = new SQL.Database(fileBuffer);
  } else {
    db = new SQL.Database();
  }

  // Initialize tables
  db.run(`
    CREATE TABLE IF NOT EXISTS categories (
      id TEXT PRIMARY KEY,
      name TEXT NOT NULL UNIQUE,
      color TEXT DEFAULT '#6366f1',
      parent_bucket TEXT,
      keywords TEXT,
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
  `);

  db.run(`
    CREATE TABLE IF NOT EXISTS tasks (
      id TEXT PRIMARY KEY,
      date TEXT NOT NULL,
      start_time TEXT NOT NULL,
      end_time TEXT NOT NULL,
      description TEXT NOT NULL,
      category_id TEXT,
      ai_suggested_category TEXT,
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
      updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY (category_id) REFERENCES categories(id)
    )
  `);

  db.run(`
    CREATE TABLE IF NOT EXISTS goals (
      id TEXT PRIMARY KEY,
      title TEXT NOT NULL,
      category_id TEXT,
      target_minutes INTEGER NOT NULL,
      period TEXT NOT NULL CHECK(period IN ('daily', 'weekly', 'monthly')),
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY (category_id) REFERENCES categories(id)
    )
  `);

  db.run(`
    CREATE TABLE IF NOT EXISTS chat_history (
      id TEXT PRIMARY KEY,
      message TEXT NOT NULL,
      role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
      context TEXT,
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
  `);

  // Insert default categories if empty
  const result = db.exec('SELECT COUNT(*) as count FROM categories');
  const count = result[0]?.values[0]?.[0] || 0;

  if (count === 0) {
    const defaultCategories = [
      { name: 'Coding', color: '#6366f1', parent_bucket: 'Technical', keywords: 'leetcode,gfg,hackerrank,codeforces,programming' },
      { name: 'Low Level Design', color: '#8b5cf6', parent_bucket: 'Technical', keywords: 'lld,design patterns,elevator,parking,splitwise' },
      { name: 'High Level Design', color: '#a855f7', parent_bucket: 'Technical', keywords: 'hld,system design,architecture,scalability' },
      { name: 'Learning', color: '#ec4899', parent_bucket: 'Growth', keywords: 'course,tutorial,reading,study' },
      { name: 'Work', color: '#f97316', parent_bucket: 'Professional', keywords: 'meeting,office,project,task' },
      { name: 'Exercise', color: '#22c55e', parent_bucket: 'Health', keywords: 'gym,workout,running,yoga' },
      { name: 'Other', color: '#64748b', parent_bucket: 'Misc', keywords: '' }
    ];

    for (const cat of defaultCategories) {
      db.run(
        'INSERT INTO categories (id, name, color, parent_bucket, keywords) VALUES (?, ?, ?, ?, ?)',
        [uuidv4(), cat.name, cat.color, cat.parent_bucket, cat.keywords]
      );
    }
  }

  saveDatabase();
  return db;
}

function saveDatabase() {
  const data = db.export();
  const buffer = Buffer.from(data);
  fs.writeFileSync(dbPath, buffer);
}

// Helper to run queries and return results as objects
function queryAll(sql, params = []) {
  const stmt = db.prepare(sql);
  if (params.length) stmt.bind(params);

  const results = [];
  while (stmt.step()) {
    results.push(stmt.getAsObject());
  }
  stmt.free();
  return results;
}

function queryOne(sql, params = []) {
  const results = queryAll(sql, params);
  return results[0] || null;
}

function runQuery(sql, params = []) {
  db.run(sql, params);
  saveDatabase();
  return { changes: db.getRowsModified() };
}

// Routes
app.get('/api/health', (req, res) => {
  res.json({ status: 'ok', timestamp: new Date().toISOString() });
});

// ===== CATEGORIES =====
app.get('/api/categories', (req, res) => {
  try {
    const categories = queryAll('SELECT * FROM categories ORDER BY name');
    res.json(categories);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.post('/api/categories', (req, res) => {
  try {
    const { name, color, parent_bucket, keywords } = req.body;
    if (!name) return res.status(400).json({ error: 'Name is required' });

    const id = uuidv4();
    runQuery(
      'INSERT INTO categories (id, name, color, parent_bucket, keywords) VALUES (?, ?, ?, ?, ?)',
      [id, name, color || '#6366f1', parent_bucket, keywords]
    );

    const category = queryOne('SELECT * FROM categories WHERE id = ?', [id]);
    res.status(201).json(category);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// ===== TASKS =====
app.get('/api/tasks', (req, res) => {
  try {
    const { date, startDate, endDate } = req.query;

    let sql = `
      SELECT t.*, c.name as category_name, c.color as category_color
      FROM tasks t
      LEFT JOIN categories c ON t.category_id = c.id
    `;
    let params = [];

    if (date) {
      sql += ' WHERE t.date = ?';
      params = [date];
    } else if (startDate && endDate) {
      sql += ' WHERE t.date BETWEEN ? AND ?';
      params = [startDate, endDate];
    }

    sql += ' ORDER BY t.date DESC, t.start_time ASC';
    const tasks = queryAll(sql, params);
    res.json(tasks);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.post('/api/tasks', (req, res) => {
  try {
    const { date, start_time, end_time, description, category_id, ai_suggested_category } = req.body;

    if (!date || !start_time || !end_time || !description) {
      return res.status(400).json({ error: 'Missing required fields' });
    }

    const id = uuidv4();
    runQuery(
      'INSERT INTO tasks (id, date, start_time, end_time, description, category_id, ai_suggested_category) VALUES (?, ?, ?, ?, ?, ?, ?)',
      [id, date, start_time, end_time, description, category_id, ai_suggested_category]
    );

    const task = queryOne('SELECT * FROM tasks WHERE id = ?', [id]);
    res.status(201).json(task);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.put('/api/tasks/:id', (req, res) => {
  try {
    const { date, start_time, end_time, description, category_id } = req.body;

    runQuery(
      `UPDATE tasks SET 
        date = COALESCE(?, date),
        start_time = COALESCE(?, start_time),
        end_time = COALESCE(?, end_time),
        description = COALESCE(?, description),
        category_id = COALESCE(?, category_id),
        updated_at = CURRENT_TIMESTAMP
      WHERE id = ?`,
      [date, start_time, end_time, description, category_id, req.params.id]
    );

    const task = queryOne('SELECT * FROM tasks WHERE id = ?', [req.params.id]);
    if (!task) return res.status(404).json({ error: 'Task not found' });
    res.json(task);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.delete('/api/tasks/:id', (req, res) => {
  try {
    const result = runQuery('DELETE FROM tasks WHERE id = ?', [req.params.id]);
    if (result.changes === 0) return res.status(404).json({ error: 'Task not found' });
    res.json({ message: 'Task deleted successfully' });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// ===== STATS =====
app.get('/api/tasks/stats/aggregate', (req, res) => {
  try {
    const { date, startDate, endDate } = req.query;

    let dateFilter = '';
    let params = [];

    if (date) {
      dateFilter = 'WHERE t.date = ?';
      params = [date];
    } else if (startDate && endDate) {
      dateFilter = 'WHERE t.date BETWEEN ? AND ?';
      params = [startDate, endDate];
    }

    const sql = `
      SELECT 
        c.name as category,
        c.color,
        SUM(
          (CAST(substr(t.end_time, 1, 2) AS INTEGER) * 60 + CAST(substr(t.end_time, 4, 2) AS INTEGER)) -
          (CAST(substr(t.start_time, 1, 2) AS INTEGER) * 60 + CAST(substr(t.start_time, 4, 2) AS INTEGER))
        ) as total_minutes
      FROM tasks t
      LEFT JOIN categories c ON t.category_id = c.id
      ${dateFilter}
      GROUP BY c.id
      ORDER BY total_minutes DESC
    `;

    const stats = queryAll(sql, params);
    res.json(stats);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// ===== GOALS =====
app.get('/api/goals', (req, res) => {
  try {
    const goals = queryAll(`
      SELECT g.*, c.name as category_name, c.color as category_color
      FROM goals g
      LEFT JOIN categories c ON g.category_id = c.id
    `);
    res.json(goals);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.post('/api/goals', (req, res) => {
  try {
    const { title, category_id, target_minutes, period } = req.body;

    if (!title || !target_minutes || !period) {
      return res.status(400).json({ error: 'Missing required fields' });
    }

    const id = uuidv4();
    runQuery(
      'INSERT INTO goals (id, title, category_id, target_minutes, period) VALUES (?, ?, ?, ?, ?)',
      [id, title, category_id, target_minutes, period]
    );

    const goal = queryOne('SELECT * FROM goals WHERE id = ?', [id]);
    res.status(201).json(goal);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.delete('/api/goals/:id', (req, res) => {
  try {
    const result = runQuery('DELETE FROM goals WHERE id = ?', [req.params.id]);
    if (result.changes === 0) return res.status(404).json({ error: 'Goal not found' });
    res.json({ message: 'Goal deleted successfully' });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// ===== AI ENDPOINTS =====
let groq = null;

// Model configuration: Primary and Fallback
const AI_MODELS = {
  primary: 'llama-3.3-70b-versatile',
  fallback: 'qwen-2.5-7b-instruct'
};

const initGroq = () => {
  if (!groq && process.env.GROQ_API_KEY) {
    const Groq = require('groq-sdk');
    groq = new Groq({ apiKey: process.env.GROQ_API_KEY });
  }
  return groq;
};

// Helper function for AI completion with fallback
async function aiCompletionWithFallback(client, messages, options = {}) {
  const { temperature = 0.7, max_tokens = 500 } = options;

  // Try primary model first
  try {
    console.log(`🤖 Trying primary model: ${AI_MODELS.primary}`);
    const completion = await client.chat.completions.create({
      messages,
      model: AI_MODELS.primary,
      temperature,
      max_tokens
    });
    return {
      result: completion.choices[0]?.message?.content,
      model: AI_MODELS.primary,
      fallback: false
    };
  } catch (primaryError) {
    console.log(`⚠️ Primary model failed: ${primaryError.message}`);
    console.log(`🔄 Falling back to: ${AI_MODELS.fallback}`);

    // Try fallback model
    try {
      const completion = await client.chat.completions.create({
        messages,
        model: AI_MODELS.fallback,
        temperature,
        max_tokens
      });
      return {
        result: completion.choices[0]?.message?.content,
        model: AI_MODELS.fallback,
        fallback: true
      };
    } catch (fallbackError) {
      console.log(`❌ Fallback model also failed: ${fallbackError.message}`);
      throw new Error('Both primary and fallback models failed');
    }
  }
}

app.post('/api/ai/categorize', async (req, res) => {
  try {
    const { description } = req.body;
    if (!description) return res.status(400).json({ error: 'Description is required' });

    const categories = queryAll('SELECT name, keywords FROM categories');

    // Keyword matching first (fastest, no API call needed)
    const descLower = description.toLowerCase();
    for (const cat of categories) {
      if (cat.keywords) {
        const keywords = cat.keywords.split(',').map(k => k.trim().toLowerCase());
        if (keywords.some(k => descLower.includes(k))) {
          return res.json({ category: cat.name, method: 'keyword' });
        }
      }
    }

    // AI with hybrid fallback
    const client = initGroq();
    if (!client) {
      return res.json({ category: 'Other', method: 'fallback' });
    }

    const categoryNames = categories.map(c => c.name).join(', ');
    const messages = [
      { role: 'system', content: `Categorize tasks. Reply with ONLY the category name. Categories: ${categoryNames}` },
      { role: 'user', content: description }
    ];

    const { result, model, fallback } = await aiCompletionWithFallback(client, messages, {
      temperature: 0.1,
      max_tokens: 50
    });

    const suggestedCategory = result?.trim() || 'Other';
    res.json({
      category: suggestedCategory,
      method: fallback ? 'ai-fallback' : 'ai',
      model
    });
  } catch (err) {
    console.error('Categorization error:', err.message);
    res.json({ category: 'Other', method: 'fallback' });
  }
});

app.post('/api/ai/chat', async (req, res) => {
  try {
    const { message } = req.body;
    if (!message) return res.status(400).json({ error: 'Message is required' });

    const client = initGroq();
    if (!client) {
      return res.status(503).json({ error: 'Set GROQ_API_KEY environment variable' });
    }

    const recentTasks = queryAll(`
      SELECT t.*, c.name as category_name FROM tasks t 
      LEFT JOIN categories c ON t.category_id = c.id 
      ORDER BY t.date DESC, t.start_time DESC LIMIT 20
    `);

    const weeklyStats = queryAll(`
      SELECT c.name as category, SUM(
        (CAST(substr(t.end_time, 1, 2) AS INTEGER) * 60 + CAST(substr(t.end_time, 4, 2) AS INTEGER)) -
        (CAST(substr(t.start_time, 1, 2) AS INTEGER) * 60 + CAST(substr(t.start_time, 4, 2) AS INTEGER))
      ) as minutes
      FROM tasks t LEFT JOIN categories c ON t.category_id = c.id
      WHERE t.date >= date('now', '-7 days') GROUP BY c.id
    `);

    const goals = queryAll('SELECT * FROM goals');

    const context = `
Tasks (last 20): ${recentTasks.map(t => `${t.date} ${t.start_time}-${t.end_time}: ${t.description} (${t.category_name})`).join('; ')}

Weekly: ${weeklyStats.map(s => `${s.category}: ${Math.round(s.minutes / 60)}h`).join(', ')}

Goals: ${goals.length > 0 ? goals.map(g => `${g.title}: ${g.target_minutes}min/${g.period}`).join(', ') : 'None set'}`;

    // Save message
    runQuery('INSERT INTO chat_history (id, message, role, context) VALUES (?, ?, ?, ?)',
      [uuidv4(), message, 'user', context]);

    const chatHistory = queryAll('SELECT message, role FROM chat_history ORDER BY created_at DESC LIMIT 10').reverse();

    const messages = [
      { role: 'system', content: `You are a productivity coach. User context:\n${context}\n\nBe encouraging and specific.` },
      ...chatHistory.map(h => ({ role: h.role, content: h.message })),
      { role: 'user', content: message }
    ];

    // Use hybrid fallback for chat
    const { result, model, fallback } = await aiCompletionWithFallback(client, messages, {
      temperature: 0.7,
      max_tokens: 500
    });

    const reply = result || 'Sorry, I could not process that.';
    runQuery('INSERT INTO chat_history (id, message, role) VALUES (?, ?, ?)', [uuidv4(), reply, 'assistant']);

    res.json({ reply, model, fallback });
  } catch (err) {
    console.error('Chat error:', err.message);
    res.status(500).json({ error: 'Failed to get AI response' });
  }
});

app.get('/api/ai/progress/:period', (req, res) => {
  try {
    const { period } = req.params;
    let dateFilter = '';

    switch (period) {
      case 'daily': dateFilter = "WHERE t.date = date('now')"; break;
      case 'weekly': dateFilter = "WHERE t.date >= date('now', '-7 days')"; break;
      case 'monthly': dateFilter = "WHERE t.date >= date('now', '-30 days')"; break;
      default: return res.status(400).json({ error: 'Use daily, weekly, or monthly' });
    }

    const stats = queryAll(`
      SELECT c.name as category, c.color, COUNT(t.id) as task_count,
        SUM((CAST(substr(t.end_time, 1, 2) AS INTEGER) * 60 + CAST(substr(t.end_time, 4, 2) AS INTEGER)) -
            (CAST(substr(t.start_time, 1, 2) AS INTEGER) * 60 + CAST(substr(t.start_time, 4, 2) AS INTEGER))) as total_minutes
      FROM tasks t LEFT JOIN categories c ON t.category_id = c.id
      ${dateFilter} GROUP BY c.id ORDER BY total_minutes DESC
    `);

    const goals = queryAll(`SELECT g.*, c.name as category_name FROM goals g 
      LEFT JOIN categories c ON g.category_id = c.id WHERE g.period = ?`, [period]);

    const goalsWithProgress = goals.map(goal => {
      const stat = stats.find(s => s.category === goal.category_name);
      const actual = stat?.total_minutes || 0;
      return { ...goal, actual_minutes: actual, progress_percent: Math.round((actual / goal.target_minutes) * 100) };
    });

    const totalMinutes = stats.reduce((sum, s) => sum + (s.total_minutes || 0), 0);
    res.json({ period, total_hours: Math.round(totalMinutes / 60 * 10) / 10, categories: stats, goals: goalsWithProgress });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// Start server
initDatabase().then(() => {
  app.listen(PORT, () => {
    console.log(`🚀 Day Tasks Visualizer API running on http://localhost:${PORT}`);
  });
}).catch(err => {
  console.error('Failed to initialize database:', err);
  process.exit(1);
});

module.exports = { app };
