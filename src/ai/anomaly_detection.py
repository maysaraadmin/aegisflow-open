"""
Anomaly detection algorithms for ticket analysis
"""
import numpy as np
from typing import List, Dict, Any, Tuple
from sklearn.ensemble import IsolationForest
from sklearn.cluster import DBSCAN
from sklearn.preprocessing import StandardScaler
import logging


class AnomalyDetector:
    """Advanced anomaly detection for ticket data"""
    
    def __init__(self):
        self.logger = logging.getLogger("ai.anomaly")
    
    def detect_statistical_anomalies(self, tickets: List[Dict]) -> List[Dict]:
        """Detect anomalies using statistical methods"""
        anomalies = []
        
        if not tickets:
            return anomalies
        
        try:
            # Extract numerical features
            features = self._extract_numerical_features(tickets)
            
            if not features:
                return anomalies
            
            # Standardize features
            scaler = StandardScaler()
            scaled_features = scaler.fit_transform(features)
            
            # Isolation Forest
            iso_forest = IsolationForest(contamination=0.1, random_state=42)
            predictions = iso_forest.fit_predict(scaled_features)
            
            # Get anomaly scores
            anomaly_scores = iso_forest.score_samples(scaled_features)
            
            # Mark anomalies
            for i, (pred, score) in enumerate(zip(predictions, anomaly_scores)):
                if pred == -1:
                    ticket = tickets[i].copy()
                    ticket['anomaly_score'] = float(score)
                    ticket['anomaly_type'] = 'statistical'
                    ticket['anomaly_reason'] = self._explain_statistical_anomaly(tickets[i], score)
                    anomalies.append(ticket)
            
            self.logger.info(f"Statistical anomaly detection found {len(anomalies)} anomalies")
            return anomalies
            
        except Exception as e:
            self.logger.error(f"Statistical anomaly detection error: {e}")
            return []
    
    def detect_cluster_anomalies(self, tickets: List[Dict]) -> List[Dict]:
        """Detect anomalies using clustering"""
        anomalies = []
        
        if not tickets:
            return anomalies
        
        try:
            # Extract text embeddings (simplified)
            text_features = self._extract_text_features(tickets)
            
            if not text_features:
                return anomalies
            
            # DBSCAN clustering
            dbscan = DBSCAN(eps=0.5, min_samples=5, metric='cosine')
            cluster_labels = dbscan.fit_predict(text_features)
            
            # Points with label -1 are noise/anomalies
            for i, label in enumerate(cluster_labels):
                if label == -1:
                    ticket = tickets[i].copy()
                    ticket['anomaly_score'] = -1.0  # Noise points
                    ticket['anomaly_type'] = 'cluster'
                    ticket['anomaly_reason'] = 'does not belong to any cluster'
                    anomalies.append(ticket)
            
            self.logger.info(f"Cluster anomaly detection found {len(anomalies)} anomalies")
            return anomalies
            
        except Exception as e:
            self.logger.error(f"Cluster anomaly detection error: {e}")
            return []
    
    def detect_temporal_anomalies(self, tickets: List[Dict]) -> List[Dict]:
        """Detect temporal anomalies in ticket patterns"""
        anomalies = []
        
        if not tickets:
            return anomalies
        
        try:
            # Group tickets by hour/day
            temporal_groups = self._group_by_time(tickets)
            
            # Find unusual patterns
            for time_period, period_tickets in temporal_groups.items():
                if len(period_tickets) > 0:
                    # Check for unusual volume
                    avg_volume = np.mean([len(tickets) for tickets in temporal_groups.values()])
                    if len(period_tickets) > avg_volume * 3:  # 3x average
                        for ticket in period_tickets:
                            ticket_copy = ticket.copy()
                            ticket_copy['anomaly_score'] = 0.8
                            ticket_copy['anomaly_type'] = 'temporal'
                            ticket_copy['anomaly_reason'] = f'unusual volume during {time_period}'
                            anomalies.append(ticket_copy)
            
            self.logger.info(f"Temporal anomaly detection found {len(anomalies)} anomalies")
            return anomalies
            
        except Exception as e:
            self.logger.error(f"Temporal anomaly detection error: {e}")
            return []
    
    def _extract_numerical_features(self, tickets: List[Dict]) -> List[List[float]]:
        """Extract numerical features for anomaly detection"""
        features = []
        
        for ticket in tickets:
            feature_vector = []
            
            # Text length features
            title_len = len(ticket.get('title', ''))
            desc_len = len(ticket.get('description', ''))
            feature_vector.extend([title_len, desc_len])
            
            # Tag count
            tag_count = len(ticket.get('tags', []))
            feature_vector.append(tag_count)
            
            # Priority score (if available)
            priority_score = ticket.get('priority_score', 0.0)
            feature_vector.append(priority_score)
            
            # Time-based features (if timestamps available)
            created_at = ticket.get('created_at')
            if created_at:
                # Extract hour of day, day of week
                if hasattr(created_at, 'hour'):
                    feature_vector.extend([created_at.hour, created_at.weekday()])
                else:
                    feature_vector.extend([0, 0])
            else:
                feature_vector.extend([0, 0])
            
            features.append(feature_vector)
        
        return features
    
    def _extract_text_features(self, tickets: List[Dict]) -> List[List[float]]:
        """Extract text features using simple TF-IDF"""
        from sklearn.feature_extraction.text import TfidfVectorizer
        
        # Combine title and description
        texts = [
            f"{ticket.get('title', '')} {ticket.get('description', '')}"
            for ticket in tickets
        ]
        
        # Filter out empty texts
        valid_texts = [text for text in texts if text.strip()]
        
        if not valid_texts:
            return []
        
        # TF-IDF vectorization
        vectorizer = TfidfVectorizer(max_features=100, stop_words='english')
        try:
            features = vectorizer.fit_transform(valid_texts).toarray()
            return features.tolist()
        except Exception:
            return []
    
    def _group_by_time(self, tickets: List[Dict]) -> Dict[str, List[Dict]]:
        """Group tickets by time periods"""
        from datetime import datetime
        
        groups = {}
        
        for ticket in tickets:
            created_at = ticket.get('created_at')
            if not created_at:
                continue
            
            # Convert to datetime if needed
            if isinstance(created_at, str):
                try:
                    created_at = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                except:
                    continue
            
            # Group by hour
            hour_key = created_at.strftime("%Y-%m-%d %H:00")
            
            if hour_key not in groups:
                groups[hour_key] = []
            groups[hour_key].append(ticket)
        
        return groups
    
    def _explain_statistical_anomaly(self, ticket: Dict, score: float) -> str:
        """Explain why a ticket is statistically anomalous"""
        reasons = []
        
        # Check text length
        title_len = len(ticket.get('title', ''))
        desc_len = len(ticket.get('description', ''))
        
        if title_len > 200:
            reasons.append("unusually long title")
        
        if desc_len > 2000:
            reasons.append("unusually long description")
        elif desc_len < 20:
            reasons.append("very short description")
        
        # Check tag count
        tag_count = len(ticket.get('tags', []))
        if tag_count > 10:
            reasons.append("many tags")
        elif tag_count == 0:
            reasons.append("no tags")
        
        # Check priority
        priority_score = ticket.get('priority_score', 0)
        if priority_score > 4.0:
            reasons.append("very high priority")
        
        return ", ".join(reasons) if reasons else "statistical outlier"
    
    def combine_anomaly_results(self, *anomaly_lists: List[Dict]) -> List[Dict]:
        """Combine results from multiple anomaly detection methods"""
        combined = {}
        
        for anomaly_list in anomaly_lists:
            for ticket in anomaly_list:
                ticket_id = ticket.get('ticket_id') or ticket.get('id')
                if not ticket_id:
                    continue
                
                if ticket_id not in combined:
                    combined[ticket_id] = ticket.copy()
                    combined[ticket_id]['anomaly_methods'] = []
                
                # Add anomaly method
                anomaly_type = ticket.get('anomaly_type', 'unknown')
                if anomaly_type not in combined[ticket_id]['anomaly_methods']:
                    combined[ticket_id]['anomaly_methods'].append(anomaly_type)
                
                # Update score to be the maximum
                current_score = combined[ticket_id].get('anomaly_score', 0)
                new_score = ticket.get('anomaly_score', 0)
                combined[ticket_id]['anomaly_score'] = max(current_score, new_score)
        
        # Convert back to list and sort by score
        result = list(combined.values())
        result.sort(key=lambda x: x.get('anomaly_score', 0), reverse=True)
        
        return result
