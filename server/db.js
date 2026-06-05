const mysql = require('mysql2/promise');
const bcrypt = require('bcrypt');
require('dotenv').config();

// Create MySQL connection pool
const pool = mysql.createPool({
    host: process.env.DB_HOST,
    user: process.env.DB_USER,
    password: process.env.DB_PASSWORD,
    database: process.env.DB_NAME,
    port: process.env.DB_PORT,
    waitForConnections: true,
    connectionLimit: 10,
    queueLimit: 0
});

async function initDB() {
    try {
        console.log('✅ Connected to MySQL database');
        
        // Create users table
        await pool.query(`
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                email VARCHAR(255) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                full_name VARCHAR(255),
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        `);
        console.log('✅ Users table ready');

        // Create doctors table
        await pool.query("DROP TABLE IF EXISTS doctors");
        await pool.query(`
            CREATE TABLE IF NOT EXISTS doctors (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                specialization VARCHAR(255) NOT NULL,
                phone VARCHAR(255) NOT NULL,
                email VARCHAR(255),
                password VARCHAR(255) NOT NULL,
                hospital VARCHAR(255),
                availability VARCHAR(255),
                experience_years INT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        `);
        console.log('✅ Doctors table ready');
        
        // Seed doctors
        const saltRounds = 10;
        const defaultPassword = await bcrypt.hash('Doctor@123', saltRounds);

        const doctors = [
            ["Dr. Devi Shetty", "Cardiologist", "+91-80-27835000", "dr.devi@narayana.health", defaultPassword, "Narayana Health City, Bangalore", "Mon-Thu, 10AM-4PM", 35],
            ["Dr. C.N. Manjunath", "Cardiologist", "+91-80-22977400", "director@jayadevacardiology.com", defaultPassword, "Jayadeva Institute, Bangalore", "Tue-Fri, 9AM-2PM", 30],
            ["Dr. Vivek Jawali", "Cardiologist", "+91-80-40134013", "dr.vivek@fortis.com", defaultPassword, "Fortis Hospital, Bannerghatta Rd", "Mon-Sat, 11AM-5PM", 28],
            ["Dr. Bhujang Shetty", "Ophthalmologist", "+91-80-26620200", "dr.bhujang@narayananethralaya.org", defaultPassword, "Narayana Nethralaya, Bangalore", "Mon-Fri, 9AM-6PM", 32],
            ["Dr. Rohit Shetty", "Ophthalmologist", "+91-80-66660655", "dr.rohit@narayananethralaya.org", defaultPassword, "Narayana Nethralaya, Bangalore", "Wed-Sat, 10AM-4PM", 22],
            ["Dr. K. Bhujang Rao", "Ophthalmologist", "+91-80-23330000", "contact@bwlionseye.org", defaultPassword, "Minto Eye Hospital, Bangalore", "Mon-Sat, 8AM-2PM", 25]
        ];

        for (const doc of doctors) {
            await pool.query(
                "INSERT INTO doctors (name, specialization, phone, email, password, hospital, availability, experience_years) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                doc
            );
        }
        console.log('✅ Seeded doctors table');

        // Create recommendations table
        await pool.query(`
            CREATE TABLE IF NOT EXISTS recommendations (
                id INT AUTO_INCREMENT PRIMARY KEY,
                risk_level VARCHAR(255) NOT NULL,
                title VARCHAR(255) NOT NULL,
                description TEXT NOT NULL,
                priority VARCHAR(255) NOT NULL,
                category VARCHAR(255)
            )
        `);
        console.log('✅ Recommendations table ready');

        // Create email_alerts table
        await pool.query("DROP TABLE IF EXISTS email_alerts");
        await pool.query(`
            CREATE TABLE IF NOT EXISTS email_alerts (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT,
                patient_name VARCHAR(255),
                recipient_email VARCHAR(255) NOT NULL,
                prediction_type VARCHAR(255) NOT NULL,
                risk_level VARCHAR(255) NOT NULL,
                sent_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
            )
        `);
        console.log('✅ Email alerts table ready');

        // Create predictions table
        await pool.query(`
            CREATE TABLE IF NOT EXISTS predictions (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT,
                prediction_type VARCHAR(255),
                input_data TEXT,
                result TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
            )
        `);
        console.log('✅ Predictions table ready');

    } catch (err) {
        console.error('❌ Error initializing MySQL database:', err.message);
    }
}

initDB();

module.exports = pool;
