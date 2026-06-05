import React from "react";
import "./Devs.css";

export default function Devs() {
  const developers = [
    { name: "Ramya B J", phone: "7795714974", gradient: "var(--gradient-primary)" },
    { name: "Aishwarya S", phone: "8217358655", gradient: "var(--gradient-tertiary)" },
    { name: "Renuka B K", phone: "8431614728", gradient: "var(--gradient-secondary)" },
  ];

  return (
    <div className="devs-container">
      <div className="devs-background"></div>
      <div className="devs-header">
        <h1 className="gradient-text">Meet Our Team</h1>
        <p className="devs-intro">The Talented individuals </p>
      </div>

      <div className="dev-grid">
        {developers.map((dev, index) => (
          <div key={index} className="dev-card" style={{ animationDelay: `${index * 0.1}s` }}>
            <div className="dev-photo" style={{ background: dev.gradient }}>
              <svg viewBox="0 0 24 24" width="48" height="48" fill="white">
                <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
                <circle cx="12" cy="7" r="4" />
              </svg>
            </div>
            <div className="dev-name">{dev.name}</div>
            <div className="dev-phone">{dev.phone}</div>

          </div>
        ))}
      </div>

      <div className="contact-box">
        <h2>Get In Touch</h2>
        <div className="contact-items">
          <div className="contact-item">
            <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z" />
            </svg>
            <span>+91 7795714974</span>
          </div>
          <div className="contact-item">
            <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z" />
              <polyline points="22,6 12,13 2,6" />
            </svg>
            <span>healthprediction@example.com</span>
          </div>
        </div>
      </div>
    </div>
  );
}