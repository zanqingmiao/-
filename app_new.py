#!/usr/bin/env python3
"""
Flask Application - Novel Management System
"""
import os
from flask import Flask, jsonify, request, send_file, session, render_template, redirect, url_for
from db import init_db

# Create Flask app
app = Flask(__name__)
app.secret_key = "dev-secret-key"

# Initialize database
try:
    init_db()
    print("Database initialized")
except Exception as e:
    print(f"Database init failed: {e}")

# Register blueprints from routes
from routes import register_blueprints
register_blueprints(app)

# Test route
@app.route("/test", methods=["GET"])
def test_route():
    return jsonify({"status": "app_new.py is working", "time": "2026-02-16"})

if __name__ == "__main__":
    app.run(debug=False, host='0.0.0.0', port=5000)
