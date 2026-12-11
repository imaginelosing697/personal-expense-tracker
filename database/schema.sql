{
    "type": "MySQLNotebook",
    "version": "1.0",
    "caption": "DB Notebook 1",
    "content": "\\about\n\n-- Expense Tracker MySQL Schema\n-- Compatible with MySQL 8.0+\n\nCREATE DATABASE IF NOT EXISTS expense_tracker\n  CHARACTER SET utf8mb4\n  COLLATE utf8mb4_unicode_ci;\n\nUSE expense_tracker;\n\nCREATE TABLE IF NOT EXISTS users (\n  id INT AUTO_INCREMENT PRIMARY KEY,\n  full_name VARCHAR(120) NOT NULL,\n  email VARCHAR(180) NOT NULL UNIQUE,\n  password_hash VARCHAR(255) NOT NULL,\n  currency VARCHAR(10) NOT NULL DEFAULT 'INR',\n  theme VARCHAR(10) NOT NULL DEFAULT 'light',\n  notify_budget_warning TINYINT(1) NOT NULL DEFAULT 1,\n  notify_budget_exceeded TINYINT(1) NOT NULL DEFAULT 1,\n  notify_goal_completed TINYINT(1) NOT NULL DEFAULT 1,\n  notify_recurring TINYINT(1) NOT NULL DEFAULT 1,\n  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,\n  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP\n) ENGINE=InnoDB;\n\nCREATE TABLE IF NOT EXISTS categories (\n  id INT AUTO_INCREMENT PRIMARY KEY,\n  user_id INT NULL,\n  name VARCHAR(80) NOT NULL,\n  type ENUM('income', 'expense') NOT NULL,\n  icon VARCHAR(60) NOT NULL DEFAULT 'fa-tag',\n  color VARCHAR(20) NOT NULL DEFAULT '#4f46e5',\n  is_custom TINYINT(1) NOT NULL DEFAULT 0,\n  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,\n  CONSTRAINT fk_categories_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,\n  INDEX idx_categories_user_type (user_id, type)\n) ENGINE=InnoDB;\n\nCREATE TABLE IF NOT EXISTS recurring_transactions (\n  id INT AUTO_INCREMENT PRIMARY KEY,\n  user_id INT NOT NULL,\n  category_id INT NOT NULL,\n  title VARCHAR(150) NOT NULL,\n  amount DECIMAL(12, 2) NOT NULL,\n  type ENUM('income', 'expense') NOT NULL,\n  payment_method VARCHAR(50) NOT NULL DEFAULT 'Bank Transfer',\n  frequency ENUM('daily', 'weekly', 'monthly', 'yearly') NOT NULL,\n  start_date DATE NOT NULL,\n  next_run_date DATE NOT NULL,\n  last_generated_date DATE NULL,\n  description TEXT NULL,\n  is_active TINYINT(1) NOT NULL DEFAULT 1,\n  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,\n  CONSTRAINT fk_recurring_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,\n  CONSTRAINT fk_recurring_category FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE RESTRICT,\n  CONSTRAINT chk_recurring_amount CHECK (amount > 0),\n  INDEX idx_recurring_user_next (user_id, is_active, next_run_date)\n) ENGINE=InnoDB;\n\nCREATE TABLE IF NOT EXISTS transactions (\n  id INT AUTO_INCREMENT PRIMARY KEY,\n  user_id INT NOT NULL,\n  category_id INT NOT NULL,\n  recurring_id INT NULL,\n  title VARCHAR(150) NOT NULL,\n  amount DECIMAL(12, 2) NOT NULL,\n  type ENUM('income', 'expense') NOT NULL,\n  transaction_date DATE NOT NULL,\n  payment_method VARCHAR(50) NOT NULL DEFAULT 'Cash',\n  description VARCHAR(500) NULL,\n  notes TEXT NULL,\n  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,\n  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,\n  CONSTRAINT fk_transactions_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,\n  CONSTRAINT fk_transactions_category FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE RESTRICT,\n  CONSTRAINT fk_transactions_recurring FOREIGN KEY (recurring_id) REFERENCES recurring_transactions(id) ON DELETE SET NULL,\n  CONSTRAINT chk_transactions_amount CHECK (amount > 0),\n  INDEX idx_transactions_user_date (user_id, transaction_date),\n  INDEX idx_transactions_user_type (user_id, type)\n) ENGINE=InnoDB;\n\nCREATE TABLE IF NOT EXISTS budgets (\n  id INT AUTO_INCREMENT PRIMARY KEY,\n  user_id INT NOT NULL,\n  category_id INT NULL,\n  month TINYINT NOT NULL,\n  year SMALLINT NOT NULL,\n  amount DECIMAL(12, 2) NOT NULL,\n  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,\n  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,\n  CONSTRAINT fk_budgets_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,\n  CONSTRAINT fk_budgets_category FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE CASCADE,\n  CONSTRAINT chk_budgets_month CHECK (month BETWEEN 1 AND 12),\n  CONSTRAINT chk_budgets_amount CHECK (amount > 0),\n  UNIQUE KEY uq_budget_user_cat_period (user_id, category_id, month, year)\n) ENGINE=InnoDB;\n\nCREATE TABLE IF NOT EXISTS savings_goals (\n  id INT AUTO_INCREMENT PRIMARY KEY,\n  user_id INT NOT NULL,\n  name VARCHAR(150) NOT NULL,\n  target_amount DECIMAL(12, 2) NOT NULL,\n  current_amount DECIMAL(12, 2) NOT NULL DEFAULT 0.00,\n  target_date DATE NOT NULL,\n  status ENUM('in_progress', 'completed') NOT NULL DEFAULT 'in_progress',\n  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,\n  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,\n  CONSTRAINT fk_goals_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,\n  CONSTRAINT chk_goals_target CHECK (target_amount > 0),\n  CONSTRAINT chk_goals_current CHECK (current_amount >= 0),\n  INDEX idx_goals_user (user_id)\n) ENGINE=InnoDB;\n\nCREATE TABLE IF NOT EXISTS notifications (\n  id INT AUTO_INCREMENT PRIMARY KEY,\n  user_id INT NOT NULL,\n  type VARCHAR(40) NOT NULL,\n  title VARCHAR(150) NOT NULL,\n  message VARCHAR(500) NOT NULL,\n  reference_key VARCHAR(120) NULL,\n  is_read TINYINT(1) NOT NULL DEFAULT 0,\n  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,\n  CONSTRAINT fk_notifications_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,\n  INDEX idx_notifications_user_read (user_id, is_read),\n  UNIQUE KEY uq_notifications_user_ref (user_id, reference_key)\n) ENGINE=InnoDB;\n\n\n",
    "options": {
        "tabSize": 4,
        "insertSpaces": true,
        "indentSize": 4,
        "defaultEOL": "CRLF",
        "trimAutoWhitespace": true
    },
    "viewState": {
        "cursorState": [
            {
                "inSelectionMode": false,
                "selectionStart": {
                    "lineNumber": 130,
                    "column": 1
                },
                "position": {
                    "lineNumber": 130,
                    "column": 1
                }
            }
        ],
        "viewState": {
            "scrollLeft": 0,
            "firstPosition": {
                "lineNumber": 92,
                "column": 1
            },
            "firstPositionDeltaTop": -16
        },
        "contributionsState": {
            "editor.contrib.folding": {},
            "editor.contrib.wordHighlighter": false
        }
    },
    "contexts": [
        {
            "state": {
                "start": 1,
                "end": 1,
                "language": "mysql",
                "result": {
                    "type": "text",
                    "text": [
                        {
                            "type": 2,
                            "content": "Welcome to the DB Notebook.\n\nUse DB Notebooks to explore MySQL data with executable SQL, JavaScript, and TypeScript code blocks.\n\n* Press Ctrl+Enter to execute or re-execute the selected code block.\n* Use Up and Down keys to move between code blocks.\n* Use Ctrl+Up and Ctrl+Down to navigate through the command history.\n\n* Execute \\sql to switch to SQL, \\js to JavaScript and \\ts to TypeScript mode.\n* Execute \\help or \\? for help;",
                            "language": "ansi"
                        }
                    ]
                },
                "currentHeight": 213,
                "currentSet": 1,
                "statements": [
                    {
                        "delimiter": ";",
                        "span": {
                            "start": 0,
                            "length": 6
                        },
                        "contentStart": 0,
                        "state": 0
                    }
                ]
            },
            "data": []
        },
        {
            "state": {
                "start": 2,
                "end": 129,
                "language": "mysql",
                "result": {
                    "type": "text",
                    "text": [
                        {
                            "type": 2,
                            "index": 0,
                            "resultId": "adafcd09-8c11-4db6-8afd-bb36786615ed",
                            "content": "OK, 1 row affected in 12.173ms"
                        },
                        {
                            "type": 2,
                            "index": 1,
                            "resultId": "4477723b-8c80-42b3-c686-49473afc5733",
                            "content": "OK, 0 records retrieved in 1.34ms"
                        },
                        {
                            "type": 2,
                            "index": 2,
                            "resultId": "18106a8a-c92f-4acf-f5f3-8c18f97a087d",
                            "content": "OK, 0 records retrieved in 51.921ms"
                        },
                        {
                            "type": 2,
                            "index": 3,
                            "resultId": "472b2c5d-84b9-4e06-a637-84ba6a7105b1",
                            "content": "OK, 0 records retrieved in 32.474ms"
                        },
                        {
                            "type": 2,
                            "index": 4,
                            "resultId": "09c45644-4f4e-49ff-a3ad-172dcaa34467",
                            "content": "OK, 0 records retrieved in 40.076ms"
                        },
                        {
                            "type": 2,
                            "index": 5,
                            "resultId": "e77c8642-eb80-41bd-d808-e1000f37a224",
                            "content": "OK, 0 records retrieved in 49.576ms"
                        },
                        {
                            "type": 2,
                            "index": 6,
                            "resultId": "5e4ac980-c3cd-4924-a8dd-88bddfaf49d8",
                            "content": "OK, 0 records retrieved in 40.736ms"
                        },
                        {
                            "type": 2,
                            "index": 7,
                            "resultId": "ccfc7931-4665-4037-aac7-39fdffa0c16b",
                            "content": "OK, 0 records retrieved in 33.371ms"
                        },
                        {
                            "type": 2,
                            "index": 8,
                            "resultId": "48d59291-8a57-4f4b-f280-9b2d0dc5ea95",
                            "content": "OK, 0 records retrieved in 33.414ms"
                        }
                    ]
                },
                "currentHeight": 179,
                "currentSet": 1,
                "statements": [
                    {
                        "delimiter": ";",
                        "span": {
                            "start": 0,
                            "length": 163
                        },
                        "contentStart": 64,
                        "state": 0
                    },
                    {
                        "delimiter": ";",
                        "span": {
                            "start": 163,
                            "length": 22
                        },
                        "contentStart": 165,
                        "state": 0
                    },
                    {
                        "delimiter": ";",
                        "span": {
                            "start": 185,
                            "length": 654
                        },
                        "contentStart": 187,
                        "state": 0
                    },
                    {
                        "delimiter": ";",
                        "span": {
                            "start": 839,
                            "length": 525
                        },
                        "contentStart": 841,
                        "state": 0
                    },
                    {
                        "delimiter": ";",
                        "span": {
                            "start": 1364,
                            "length": 937
                        },
                        "contentStart": 1366,
                        "state": 0
                    },
                    {
                        "delimiter": ";",
                        "span": {
                            "start": 2301,
                            "length": 1068
                        },
                        "contentStart": 2303,
                        "state": 0
                    },
                    {
                        "delimiter": ";",
                        "span": {
                            "start": 3369,
                            "length": 755
                        },
                        "contentStart": 3371,
                        "state": 0
                    },
                    {
                        "delimiter": ";",
                        "span": {
                            "start": 4124,
                            "length": 734
                        },
                        "contentStart": 4126,
                        "state": 0
                    },
                    {
                        "delimiter": ";",
                        "span": {
                            "start": 4858,
                            "length": 566
                        },
                        "contentStart": 4860,
                        "state": 0
                    },
                    {
                        "delimiter": ";",
                        "span": {
                            "start": 5424,
                            "length": 2
                        },
                        "contentStart": 5423,
                        "state": 3
                    }
                ]
            },
            "data": []
        },
        {
            "state": {
                "start": 130,
                "end": 130,
                "language": "mysql",
                "currentSet": 1,
                "statements": [
                    {
                        "delimiter": ";",
                        "span": {
                            "start": 0,
                            "length": 0
                        },
                        "contentStart": 0,
                        "state": 0
                    }
                ]
            },
            "data": []
        }
    ]
}