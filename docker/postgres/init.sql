-- AegisFlow PostgreSQL initialization script

-- Create database if not exists
CREATE DATABASE aegisflow;

-- Connect to aegisflow database
\c aegisflow;

-- Create tickets table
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

-- Create indexes for tickets
CREATE INDEX IF NOT EXISTS idx_tickets_source ON tickets(source);
CREATE INDEX IF NOT EXISTS idx_tickets_status ON tickets(status);
CREATE INDEX IF NOT EXISTS idx_tickets_priority ON tickets(priority);
CREATE INDEX IF NOT EXISTS idx_tickets_created_at ON tickets(created_at);
CREATE INDEX IF NOT EXISTS idx_tickets_updated_at ON tickets(updated_at);
CREATE INDEX IF NOT EXISTS idx_tickets_tags ON tickets USING GIN(tags);
CREATE INDEX IF NOT EXISTS idx_tickets_priority_score ON tickets(priority_score);

-- Create anomalies table
CREATE TABLE IF NOT EXISTS anomalies (
    id SERIAL PRIMARY KEY,
    ticket_id VARCHAR(255),
    source VARCHAR(50),
    anomaly_score FLOAT,
    anomaly_type VARCHAR(50),
    anomaly_reason TEXT,
    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    metadata JSONB,
    FOREIGN KEY (ticket_id) REFERENCES tickets(ticket_id) ON DELETE CASCADE
);

-- Create indexes for anomalies
CREATE INDEX IF NOT EXISTS idx_anomalies_ticket_id ON anomalies(ticket_id);
CREATE INDEX IF NOT EXISTS idx_anomalies_source ON anomalies(source);
CREATE INDEX IF NOT EXISTS idx_anomalies_detected_at ON anomalies(detected_at);
CREATE INDEX IF NOT EXISTS idx_anomalies_score ON anomalies(anomaly_score);

-- Create pipeline runs table for tracking
CREATE TABLE IF NOT EXISTS pipeline_runs (
    id SERIAL PRIMARY KEY,
    status VARCHAR(20) NOT NULL,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    duration_seconds FLOAT,
    tickets_processed INTEGER DEFAULT 0,
    anomalies_detected INTEGER DEFAULT 0,
    error_message TEXT,
    metadata JSONB
);

-- Create indexes for pipeline runs
CREATE INDEX IF NOT EXISTS idx_pipeline_runs_status ON pipeline_runs(status);
CREATE INDEX IF NOT EXISTS idx_pipeline_runs_started_at ON pipeline_runs(started_at);

-- Create metrics table for detailed tracking
CREATE TABLE IF NOT EXISTS metrics (
    id SERIAL PRIMARY KEY,
    metric_name VARCHAR(100) NOT NULL,
    metric_value FLOAT NOT NULL,
    metric_type VARCHAR(20) NOT NULL, -- counter, gauge, timing
    tags JSONB,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for metrics
CREATE INDEX IF NOT EXISTS idx_metrics_name ON metrics(metric_name);
CREATE INDEX IF NOT EXISTS idx_metrics_timestamp ON metrics(timestamp);
CREATE INDEX IF NOT EXISTS idx_metrics_type ON metrics(metric_type);

-- Create user sessions table (for future authentication)
CREATE TABLE IF NOT EXISTS user_sessions (
    id SERIAL PRIMARY KEY,
    user_id VARCHAR(255) NOT NULL,
    session_token VARCHAR(255) UNIQUE NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_accessed TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    metadata JSONB
);

-- Create indexes for user sessions
CREATE INDEX IF NOT EXISTS idx_user_sessions_token ON user_sessions(session_token);
CREATE INDEX IF NOT EXISTS idx_user_sessions_user_id ON user_sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_user_sessions_expires_at ON user_sessions(expires_at);

-- Create audit log table
CREATE TABLE IF NOT EXISTS audit_log (
    id SERIAL PRIMARY KEY,
    action VARCHAR(100) NOT NULL,
    user_id VARCHAR(255),
    resource_type VARCHAR(50),
    resource_id VARCHAR(255),
    details JSONB,
    ip_address INET,
    user_agent TEXT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for audit log
CREATE INDEX IF NOT EXISTS idx_audit_log_action ON audit_log(action);
CREATE INDEX IF NOT EXISTS idx_audit_log_user_id ON audit_log(user_id);
CREATE INDEX IF NOT EXISTS idx_audit_log_timestamp ON audit_log(timestamp);
CREATE INDEX IF NOT EXISTS idx_audit_log_resource ON audit_log(resource_type, resource_id);

-- Insert sample data (optional)
-- This will be handled by the seed_data.py script

-- Create views for common queries
CREATE OR REPLACE VIEW ticket_summary AS
SELECT 
    source,
    status,
    priority,
    COUNT(*) as count,
    AVG(priority_score) as avg_priority_score,
    DATE_TRUNC('day', created_at) as date
FROM tickets 
WHERE created_at >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY source, status, priority, DATE_TRUNC('day', created_at)
ORDER BY date DESC, count DESC;

CREATE OR REPLACE VIEW recent_anomalies AS
SELECT 
    a.*,
    t.title,
    t.status,
    t.priority
FROM anomalies a
JOIN tickets t ON a.ticket_id = t.ticket_id
WHERE a.detected_at >= CURRENT_DATE - INTERVAL '7 days'
ORDER BY a.detected_at DESC;

-- Grant permissions (adjust as needed)
-- GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO aegisflow_user;
-- GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO aegisflow_user;

-- Create functions for common operations
CREATE OR REPLACE FUNCTION update_ticket_modified()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create trigger to automatically update updated_at
DROP TRIGGER IF EXISTS trigger_update_ticket_modified ON tickets;
CREATE TRIGGER trigger_update_ticket_modified
    BEFORE UPDATE ON tickets
    FOR EACH ROW
    EXECUTE FUNCTION update_ticket_modified();

-- Create function for ticket statistics
CREATE OR REPLACE FUNCTION get_ticket_stats(days_back INTEGER DEFAULT 7)
RETURNS TABLE(
    source VARCHAR,
    status VARCHAR,
    priority VARCHAR,
    count BIGINT,
    avg_priority_score DOUBLE PRECISION,
    date DATE
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        t.source,
        t.status,
        t.priority,
        COUNT(*)::BIGINT,
        AVG(t.priority_score),
        DATE_TRUNC('day', t.created_at)::DATE
    FROM tickets t
    WHERE t.created_at >= CURRENT_DATE - INTERVAL '1 day' * days_back
    GROUP BY t.source, t.status, t.priority, DATE_TRUNC('day', t.created_at)
    ORDER BY date DESC, count DESC;
END;
$$ LANGUAGE plpgsql;

-- Create function for cleanup
CREATE OR REPLACE FUNCTION cleanup_old_data(days_to_keep INTEGER DEFAULT 90)
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER := 0;
BEGIN
    -- Clean old metrics
    DELETE FROM metrics 
    WHERE timestamp < CURRENT_DATE - INTERVAL '1 day' * days_to_keep;
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    
    -- Clean old audit logs
    DELETE FROM audit_log 
    WHERE timestamp < CURRENT_DATE - INTERVAL '1 day' * days_to_keep;
    GET DIAGNOSTICS deleted_count = deleted_count + ROW_COUNT;
    
    -- Clean expired sessions
    DELETE FROM user_sessions 
    WHERE expires_at < CURRENT_TIMESTAMP;
    GET DIAGNOSTICS deleted_count = deleted_count + ROW_COUNT;
    
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- Log initialization
DO $$
BEGIN
    RAISE NOTICE 'AegisFlow database initialized successfully';
END $$;
