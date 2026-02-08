#!/usr/bin/env python3
"""
Database initialization script for AegisFlow
"""
import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.connectors.postgres_client import PostgresManager
from src.config.settings import settings


def init_database():
    """Initialize the AegisFlow database"""
    print("🗄️  Initializing AegisFlow database...")
    
    try:
        db = PostgresManager()
        
        # Test connection
        if not db.health_check():
            print("❌ Database connection failed")
            return False
        
        print("✅ Database connection successful")
        
        # The database schema is created by the init.sql script in Docker
        # Here we can add any additional initialization
        
        # Check if tables exist
        tables_check = db.execute_query("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
        """)
        
        if tables_check:
            print(f"✅ Found {len(tables_check)} tables in database")
            
            # Print table names
            table_names = [table['table_name'] for table in tables_check]
            print(f"   Tables: {', '.join(table_names)}")
        else:
            print("⚠️  No tables found - database may not be properly initialized")
        
        # Test basic operations
        print("🧪 Testing database operations...")
        
        # Test insert
        test_ticket = {
            "ticket_id": "test-ticket-001",
            "source": "test",
            "source_id": "001",
            "title": "Test Ticket",
            "description": "This is a test ticket for database initialization",
            "status": "open",
            "priority": "medium",
            "tags": ["test", "init"],
            "priority_score": 1.0,
            "metadata": {"test": True}
        }
        
        if db.execute_command("""
            INSERT INTO tickets (
                ticket_id, source, source_id, title, description, status, priority,
                tags, priority_score, metadata
            ) VALUES (
                :ticket_id, :source, :source_id, :title, :description, :status, :priority,
                :tags, :priority_score, :metadata
            )
        """, test_ticket):
            print("✅ Test ticket insert successful")
            
            # Test select
            tickets = db.execute_query("SELECT * FROM tickets WHERE ticket_id = 'test-ticket-001'")
            if tickets:
                print("✅ Test ticket select successful")
                
                # Clean up test data
                db.execute_command("DELETE FROM tickets WHERE ticket_id = 'test-ticket-001'")
                print("✅ Test data cleanup successful")
            else:
                print("❌ Test ticket select failed")
                return False
        else:
            print("❌ Test ticket insert failed")
            return False
        
        print("✅ Database initialization complete!")
        return True
        
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        return False


def create_sample_data():
    """Create sample data for testing"""
    print("📝 Creating sample data...")
    
    try:
        db = PostgresManager()
        
        sample_tickets = [
            {
                "ticket_id": "sample-jira-001",
                "source": "jira",
                "source_id": "JIRA-001",
                "title": "Login page not loading",
                "description": "Users are reporting that the login page is not loading properly. The page shows a blank white screen and no error messages.",
                "status": "open",
                "priority": "high",
                "assignee": "john.doe@example.com",
                "reporter": "user@example.com",
                "tags": ["bug", "ui", "login"],
                "priority_score": 4.0,
                "metadata": {"issue_type": "Bug", "project": "WEB"}
            },
            {
                "ticket_id": "sample-zendesk-001",
                "source": "zendesk",
                "source_id": "1001",
                "title": "Cannot reset password",
                "description": "Customer is unable to reset their password. The reset email is not being received.",
                "status": "pending",
                "priority": "medium",
                "assignee": "support@example.com",
                "reporter": "customer@example.com",
                "tags": ["password", "email", "account"],
                "priority_score": 3.0,
                "metadata": {"type": "Question", "via": "web"}
            },
            {
                "ticket_id": "sample-zoho-001",
                "source": "zoho",
                "source_id": "ZOHO-001",
                "title": "API rate limiting issues",
                "description": "Our integration is hitting API rate limits during peak hours. Need to investigate and optimize API calls.",
                "status": "in_progress",
                "priority": "critical",
                "assignee": "dev-team@example.com",
                "reporter": "system@example.com",
                "tags": ["api", "integration", "performance"],
                "priority_score": 4.5,
                "metadata": {"category": "Technical", "module": "API"}
            }
        ]
        
        # Insert sample tickets
        for ticket in sample_tickets:
            db.execute_command("""
                INSERT INTO tickets (
                    ticket_id, source, source_id, title, description, status, priority,
                    assignee, reporter, tags, priority_score, metadata
                ) VALUES (
                    :ticket_id, :source, :source_id, :title, :description, :status, :priority,
                    :assignee, :reporter, :tags, :priority_score, :metadata
                )
                ON CONFLICT (ticket_id) DO NOTHING
            """, ticket)
        
        print(f"✅ Created {len(sample_tickets)} sample tickets")
        
        # Create sample anomalies
        sample_anomalies = [
            {
                "ticket_id": "sample-jira-001",
                "source": "jira",
                "anomaly_score": 0.8,
                "anomaly_type": "statistical",
                "anomaly_reason": "unusually high priority score",
                "metadata": {"detection_method": "isolation_forest"}
            },
            {
                "ticket_id": "sample-zoho-001",
                "source": "zoho",
                "anomaly_score": 0.9,
                "anomaly_type": "cluster",
                "anomaly_reason": "does not belong to any cluster",
                "metadata": {"detection_method": "dbscan"}
            }
        ]
        
        # Insert sample anomalies
        for anomaly in sample_anomalies:
            db.execute_command("""
                INSERT INTO anomalies (
                    ticket_id, source, anomaly_score, anomaly_type, anomaly_reason, metadata
                ) VALUES (
                    :ticket_id, :source, :anomaly_score, :anomaly_type, :anomaly_reason, :metadata
                )
                ON CONFLICT DO NOTHING
            """, anomaly)
        
        print(f"✅ Created {len(sample_anomalies)} sample anomalies")
        
        # Create sample pipeline run
        db.execute_command("""
            INSERT INTO pipeline_runs (
                status, duration_seconds, tickets_processed, anomalies_detected, metadata
            ) VALUES (
                'completed', 45.2, 3, 2, '{"version": "1.0.0", "test": true}'
            )
        """)
        
        print("✅ Created sample pipeline run")
        
        print("✅ Sample data creation complete!")
        return True
        
    except Exception as e:
        print(f"❌ Sample data creation failed: {e}")
        return False


def main():
    """Main function"""
    print("🚀 AegisFlow Database Initialization")
    print("=" * 50)
    
    # Initialize database
    if not init_database():
        sys.exit(1)
    
    print()
    
    # Ask if user wants sample data
    create_samples = input("Create sample data? (y/N): ").lower().strip()
    
    if create_samples in ['y', 'yes']:
        if not create_sample_data():
            sys.exit(1)
    
    print()
    print("🎉 Database initialization complete!")
    print("You can now start the AegisFlow application.")


if __name__ == "__main__":
    main()
