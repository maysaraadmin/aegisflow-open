"""
PostgreSQL client for data storage and retrieval
"""
import psycopg2
from psycopg2.extras import RealDictCursor
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from typing import List, Dict, Any, Optional
import logging
from datetime import datetime

from ..config.settings import settings


class PostgresManager:
    """PostgreSQL database manager"""
    
    def __init__(self):
        self.logger = logging.getLogger("storage.postgres")
        self.database_url = settings.DATABASE_URL
        self.engine = None
        self.SessionLocal = None
        
        # Initialize SQLAlchemy
        self._init_db()
    
    def _init_db(self):
        """Initialize database connection"""
        try:
            self.engine = create_engine(self.database_url)
            self.SessionLocal = sessionmaker(bind=self.engine)
            self.logger.info("PostgreSQL connection initialized")
        except Exception as e:
            self.logger.error(f"Failed to initialize PostgreSQL: {e}")
            raise
    
    def get_session(self):
        """Get database session"""
        return self.SessionLocal()
    
    def execute_query(self, query: str, params: Dict = None) -> List[Dict]:
        """Execute a query and return results"""
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text(query), params or {})
                return [dict(row) for row in result]
        except Exception as e:
            self.logger.error(f"Query execution error: {e}")
            return []
    
    def execute_command(self, command: str, params: Dict = None) -> bool:
        """Execute a command (INSERT, UPDATE, DELETE)"""
        try:
            with self.engine.connect() as conn:
                conn.execute(text(command), params or {})
                conn.commit()
                return True
        except Exception as e:
            self.logger.error(f"Command execution error: {e}")
            return False
    
    async def store_tickets(self, tickets: List[Dict]) -> bool:
        """Store tickets in database"""
        try:
            # Create tickets table if not exists
            create_table_query = """
            CREATE TABLE IF NOT EXISTS tickets (
                ticket_id VARCHAR(255) PRIMARY KEY,
                source VARCHAR(50) NOT NULL,
                source_id VARCHAR(255) NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                status VARCHAR(50),
                priority VARCHAR(50),
                assignee VARCHAR(255),
                reporter VARCHAR(255),
                created_at TIMESTAMP,
                updated_at TIMESTAMP,
                resolved_at TIMESTAMP,
                tags TEXT[],
                summary TEXT,
                priority_score FLOAT DEFAULT 0.0,
                metadata JSONB,
                processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            
            CREATE INDEX IF NOT EXISTS idx_tickets_source ON tickets(source);
            CREATE INDEX IF NOT EXISTS idx_tickets_status ON tickets(status);
            CREATE INDEX IF NOT EXISTS idx_tickets_created_at ON tickets(created_at);
            CREATE INDEX IF NOT EXISTS idx_tickets_tags ON tickets USING GIN(tags);
            """
            
            self.execute_command(create_table_query)
            
            # Insert tickets
            for ticket in tickets:
                insert_query = """
                INSERT INTO tickets (
                    ticket_id, source, source_id, title, description, status, priority,
                    assignee, reporter, created_at, updated_at, resolved_at, tags,
                    summary, priority_score, metadata
                ) VALUES (
                    :ticket_id, :source, :source_id, :title, :description, :status, :priority,
                    :assignee, :reporter, :created_at, :updated_at, :resolved_at, :tags,
                    :summary, :priority_score, :metadata
                )
                ON CONFLICT (ticket_id) DO UPDATE SET
                    title = EXCLUDED.title,
                    description = EXCLUDED.description,
                    status = EXCLUDED.status,
                    priority = EXCLUDED.priority,
                    assignee = EXCLUDED.assignee,
                    reporter = EXCLUDED.reporter,
                    updated_at = EXCLUDED.updated_at,
                    resolved_at = EXCLUDED.resolved_at,
                    tags = EXCLUDED.tags,
                    summary = EXCLUDED.summary,
                    priority_score = EXCLUDED.priority_score,
                    metadata = EXCLUDED.metadata,
                    processed_at = CURRENT_TIMESTAMP
                """
                
                self.execute_command(insert_query, ticket)
            
            self.logger.info(f"Stored {len(tickets)} tickets in database")
            return True
            
        except Exception as e:
            self.logger.error(f"Error storing tickets: {e}")
            return False
    
    async def get_tickets(self, source: str = None, status: str = None, 
                         limit: int = 100) -> List[Dict]:
        """Get tickets from database"""
        try:
            query = "SELECT * FROM tickets WHERE 1=1"
            params = {}
            
            if source:
                query += " AND source = :source"
                params["source"] = source
            
            if status:
                query += " AND status = :status"
                params["status"] = status
            
            query += " ORDER BY created_at DESC LIMIT :limit"
            params["limit"] = limit
            
            return self.execute_query(query, params)
            
        except Exception as e:
            self.logger.error(f"Error retrieving tickets: {e}")
            return []
    
    async def get_ticket_stats(self) -> Dict:
        """Get ticket statistics"""
        try:
            stats_query = """
            SELECT 
                source,
                status,
                priority,
                COUNT(*) as count,
                AVG(priority_score) as avg_priority_score,
                DATE_TRUNC('day', created_at) as date
            FROM tickets 
            WHERE created_at >= CURRENT_DATE - INTERVAL '7 days'
            GROUP BY source, status, priority, DATE_TRUNC('day', created_at)
            ORDER BY date DESC, count DESC
            """
            
            return self.execute_query(stats_query)
            
        except Exception as e:
            self.logger.error(f"Error getting ticket stats: {e}")
            return {}
    
    async def store_anomalies(self, anomalies: List[Dict]) -> bool:
        """Store detected anomalies"""
        try:
            # Create anomalies table if not exists
            create_table_query = """
            CREATE TABLE IF NOT EXISTS anomalies (
                id SERIAL PRIMARY KEY,
                ticket_id VARCHAR(255),
                source VARCHAR(50),
                anomaly_score FLOAT,
                anomaly_reason TEXT,
                detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                metadata JSONB,
                FOREIGN KEY (ticket_id) REFERENCES tickets(ticket_id)
            );
            
            CREATE INDEX IF NOT EXISTS idx_anomalies_ticket_id ON anomalies(ticket_id);
            CREATE INDEX IF NOT EXISTS idx_anomalies_detected_at ON anomalies(detected_at);
            """
            
            self.execute_command(create_table_query)
            
            # Insert anomalies
            for anomaly in anomalies:
                insert_query = """
                INSERT INTO anomalies (
                    ticket_id, source, anomaly_score, anomaly_reason, metadata
                ) VALUES (
                    :ticket_id, :source, :anomaly_score, :anomaly_reason, :metadata
                )
                """
                
                self.execute_command(insert_query, anomaly)
            
            self.logger.info(f"Stored {len(anomalies)} anomalies in database")
            return True
            
        except Exception as e:
            self.logger.error(f"Error storing anomalies: {e}")
            return False
    
    async def get_anomalies(self, days_back: int = 7) -> List[Dict]:
        """Get recent anomalies"""
        try:
            query = """
            SELECT a.*, t.title, t.status, t.priority
            FROM anomalies a
            JOIN tickets t ON a.ticket_id = t.ticket_id
            WHERE a.detected_at >= CURRENT_DATE - INTERVAL :days_back days
            ORDER BY a.detected_at DESC
            """
            
            return self.execute_query(query, {"days_back": days_back})
            
        except Exception as e:
            self.logger.error(f"Error retrieving anomalies: {e}")
            return []
    
    def health_check(self) -> bool:
        """Check database health"""
        try:
            result = self.execute_query("SELECT 1 as health_check")
            return len(result) > 0
        except Exception as e:
            self.logger.error(f"Database health check failed: {e}")
            return False
