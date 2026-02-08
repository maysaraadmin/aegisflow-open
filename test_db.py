#!/usr/bin/env python3
"""
Test database connection
"""
import psycopg2
import os

# Test different connection strings
connections = [
    "postgresql://aegisflow:aegisflow@127.0.0.1:5432/aegisflow",
    "postgresql://aegisflow:aegisflow@localhost:5432/aegisflow",
    "postgresql://postgres:password@127.0.0.1:5432/aegisflow",
    "postgresql://postgres:password@localhost:5432/aegisflow",
]

for conn_str in connections:
    try:
        print(f"Testing: {conn_str}")
        conn = psycopg2.connect(conn_str)
        print("✅ SUCCESS!")
        conn.close()
        break
    except Exception as e:
        print(f"❌ FAILED: {e}")
        print()
