#!/usr/bin/env python3
"""
Health check script for AegisFlow services
"""
import sys
import asyncio
import requests
import psycopg2
import redis
from datetime import datetime
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.connectors.postgres_client import PostgresManager
from src.connectors.redis_client import RedisManager
from src.connectors.minio_client import MinioManager
from src.config.settings import settings


class HealthChecker:
    """Comprehensive health checker for AegisFlow"""
    
    def __init__(self):
        self.results = {}
        self.overall_status = "healthy"
    
    def check_postgresql(self) -> dict:
        """Check PostgreSQL health"""
        try:
            db = PostgresManager()
            
            # Test connection
            if db.health_check():
                # Test query
                result = db.execute_query("SELECT 1 as test")
                
                if result and result[0].get('test') == 1:
                    return {
                        "status": "healthy",
                        "message": "PostgreSQL connection and query successful",
                        "timestamp": datetime.utcnow().isoformat()
                    }
                else:
                    return {
                        "status": "unhealthy",
                        "message": "PostgreSQL query failed",
                        "timestamp": datetime.utcnow().isoformat()
                    }
            else:
                return {
                    "status": "unhealthy",
                    "message": "PostgreSQL connection failed",
                    "timestamp": datetime.utcnow().isoformat()
                }
                
        except Exception as e:
            return {
                "status": "unhealthy",
                "message": f"PostgreSQL error: {str(e)}",
                "timestamp": datetime.utcnow().isoformat()
            }
    
    def check_redis(self) -> dict:
        """Check Redis health"""
        try:
            redis_manager = RedisManager()
            
            if redis_manager.health_check():
                # Test set/get
                test_key = "health_check_test"
                test_value = "test_value"
                
                redis_manager.set(test_key, test_value, ttl=10)
                retrieved_value = redis_manager.get(test_key)
                
                if retrieved_value == test_value:
                    redis_manager.delete(test_key)
                    return {
                        "status": "healthy",
                        "message": "Redis connection and operations successful",
                        "timestamp": datetime.utcnow().isoformat()
                    }
                else:
                    return {
                        "status": "unhealthy",
                        "message": "Redis operations failed",
                        "timestamp": datetime.utcnow().isoformat()
                    }
            else:
                return {
                    "status": "unhealthy",
                    "message": "Redis connection failed",
                    "timestamp": datetime.utcnow().isoformat()
                }
                
        except Exception as e:
            return {
                "status": "unhealthy",
                "message": f"Redis error: {str(e)}",
                "timestamp": datetime.utcnow().isoformat()
            }
    
    def check_minio(self) -> dict:
        """Check MinIO health"""
        try:
            minio_manager = MinioManager()
            
            # Test bucket access
            buckets = ["tickets-raw", "tickets-processed", "logs"]
            
            for bucket in buckets:
                if not minio_manager.client.bucket_exists(bucket):
                    return {
                        "status": "unhealthy",
                        "message": f"MinIO bucket {bucket} does not exist",
                        "timestamp": datetime.utcnow().isoformat()
                    }
            
            # Test file operations
            test_data = {"test": "health_check"}
            test_object = "health_check_test.json"
            
            if minio_manager.upload_json("logs", test_object, test_data):
                retrieved_data = minio_manager.download_json("logs", test_object)
                
                if retrieved_data and retrieved_data.get("test") == "health_check":
                    minio_manager.delete_object("logs", test_object)
                    return {
                        "status": "healthy",
                        "message": "MinIO connection and operations successful",
                        "timestamp": datetime.utcnow().isoformat()
                    }
                else:
                    return {
                        "status": "unhealthy",
                        "message": "MinIO file operations failed",
                        "timestamp": datetime.utcnow().isoformat()
                    }
            else:
                return {
                    "status": "unhealthy",
                    "message": "MinIO upload failed",
                    "timestamp": datetime.utcnow().isoformat()
                }
                
        except Exception as e:
            return {
                "status": "unhealthy",
                "message": f"MinIO error: {str(e)}",
                "timestamp": datetime.utcnow().isoformat()
            }
    
    def check_api(self) -> dict:
        """Check FastAPI health"""
        try:
            response = requests.get("http://localhost:8000/health", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "status": data.get("status", "unknown"),
                    "message": "API health check successful",
                    "details": data,
                    "timestamp": datetime.utcnow().isoformat()
                }
            else:
                return {
                    "status": "unhealthy",
                    "message": f"API returned status code: {response.status_code}",
                    "timestamp": datetime.utcnow().isoformat()
                }
                
        except requests.exceptions.ConnectionError:
            return {
                "status": "unhealthy",
                "message": "API connection failed (service not running)",
                "timestamp": datetime.utcnow().isoformat()
            }
        except requests.exceptions.Timeout:
            return {
                "status": "unhealthy",
                "message": "API health check timed out",
                "timestamp": datetime.utcnow().isoformat()
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "message": f"API error: {str(e)}",
                "timestamp": datetime.utcnow().isoformat()
            }
    
    def check_docker_services(self) -> dict:
        """Check Docker services status"""
        try:
            import subprocess
            
            # Get docker-compose status
            result = subprocess.run(
                ["docker-compose", "ps"],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')
                services = {}
                
                for line in lines[2:]:  # Skip header lines
                    if line.strip():
                        parts = line.split()
                        if len(parts) >= 3:
                            service_name = parts[0]
                            status = parts[1] if parts[1] != "Name" else "unknown"
                            services[service_name] = status
                
                # Check if all critical services are running
                critical_services = ["postgres", "redis", "minio"]
                running_services = [name for name, status in services.items() if "Up" in status]
                
                if all(service in running_services for service in critical_services):
                    return {
                        "status": "healthy",
                        "message": "All critical Docker services running",
                        "services": services,
                        "timestamp": datetime.utcnow().isoformat()
                    }
                else:
                    return {
                        "status": "unhealthy",
                        "message": "Some critical Docker services not running",
                        "services": services,
                        "timestamp": datetime.utcnow().isoformat()
                    }
            else:
                return {
                    "status": "unhealthy",
                    "message": "Failed to get Docker services status",
                    "timestamp": datetime.utcnow().isoformat()
                }
                
        except Exception as e:
            return {
                "status": "unhealthy",
                "message": f"Docker services check error: {str(e)}",
                "timestamp": datetime.utcnow().isoformat()
            }
    
    def check_disk_space(self) -> dict:
        """Check disk space"""
        try:
            import shutil
            
            total, used, free = shutil.disk_usage("/")
            
            free_percent = (free / total) * 100
            
            if free_percent < 10:  # Less than 10% free
                status = "unhealthy"
                message = f"Low disk space: {free_percent:.1f}% free"
            elif free_percent < 20:  # Less than 20% free
                status = "degraded"
                message = f"Moderate disk space: {free_percent:.1f}% free"
            else:
                status = "healthy"
                message = f"Sufficient disk space: {free_percent:.1f}% free"
            
            return {
                "status": status,
                "message": message,
                "details": {
                    "total_gb": total // (1024**3),
                    "used_gb": used // (1024**3),
                    "free_gb": free // (1024**3),
                    "free_percent": free_percent
                },
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return {
                "status": "unhealthy",
                "message": f"Disk space check error: {str(e)}",
                "timestamp": datetime.utcnow().isoformat()
            }
    
    def check_memory_usage(self) -> dict:
        """Check memory usage"""
        try:
            import psutil
            
            memory = psutil.virtual_memory()
            
            if memory.percent > 90:
                status = "unhealthy"
                message = f"High memory usage: {memory.percent:.1f}%"
            elif memory.percent > 80:
                status = "degraded"
                message = f"Moderate memory usage: {memory.percent:.1f}%"
            else:
                status = "healthy"
                message = f"Normal memory usage: {memory.percent:.1f}%"
            
            return {
                "status": status,
                "message": message,
                "details": {
                    "total_gb": memory.total // (1024**3),
                    "available_gb": memory.available // (1024**3),
                    "used_gb": memory.used // (1024**3),
                    "percent": memory.percent
                },
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return {
                "status": "unhealthy",
                "message": f"Memory check error: {str(e)}",
                "timestamp": datetime.utcnow().isoformat()
            }
    
    def run_all_checks(self) -> dict:
        """Run all health checks"""
        print("🔍 Running AegisFlow health checks...\n")
        
        # Run all checks
        checks = {
            "postgresql": self.check_postgresql(),
            "redis": self.check_redis(),
            "minio": self.check_minio(),
            "api": self.check_api(),
            "docker_services": self.check_docker_services(),
            "disk_space": self.check_disk_space(),
            "memory_usage": self.check_memory_usage()
        }
        
        # Determine overall status
        unhealthy_count = sum(1 for check in checks.values() if check["status"] == "unhealthy")
        degraded_count = sum(1 for check in checks.values() if check["status"] == "degraded")
        
        if unhealthy_count > 0:
            self.overall_status = "unhealthy"
        elif degraded_count > 0:
            self.overall_status = "degraded"
        else:
            self.overall_status = "healthy"
        
        return {
            "overall_status": self.overall_status,
            "checks": checks,
            "summary": {
                "total_checks": len(checks),
                "healthy": sum(1 for check in checks.values() if check["status"] == "healthy"),
                "degraded": degraded_count,
                "unhealthy": unhealthy_count
            },
            "timestamp": datetime.utcnow().isoformat()
        }
    
    def print_results(self, results: dict):
        """Print health check results"""
        status_icons = {
            "healthy": "✅",
            "degraded": "⚠️",
            "unhealthy": "❌"
        }
        
        # Overall status
        overall_icon = status_icons[results["overall_status"]]
        print(f"{overall_icon} Overall Status: {results['overall_status'].upper()}")
        print(f"📊 Summary: {results['summary']['healthy']} healthy, {results['summary']['degraded']} degraded, {results['summary']['unhealthy']} unhealthy")
        print()
        
        # Individual checks
        for check_name, check_result in results["checks"].items():
            icon = status_icons[check_result["status"]]
            print(f"{icon} {check_name.replace('_', ' ').title()}: {check_result['status'].upper()}")
            print(f"   {check_result['message']}")
            
            if "details" in check_result:
                details = check_result["details"]
                if isinstance(details, dict):
                    for key, value in details.items():
                        print(f"   {key}: {value}")
            
            print()
        
        # Recommendations
        if results["overall_status"] != "healthy":
            print("🔧 Recommendations:")
            
            for check_name, check_result in results["checks"].items():
                if check_result["status"] == "unhealthy":
                    print(f"   • Fix {check_name.replace('_', ' ')}: {check_result['message']}")
                elif check_result["status"] == "degraded":
                    print(f"   • Monitor {check_name.replace('_', ' ')}: {check_result['message']}")
            
            print()


def main():
    """Main function"""
    checker = HealthChecker()
    results = checker.run_all_checks()
    
    # Print results
    checker.print_results(results)
    
    # Exit with appropriate code
    if results["overall_status"] == "healthy":
        sys.exit(0)
    elif results["overall_status"] == "degraded":
        sys.exit(1)
    else:
        sys.exit(2)


if __name__ == "__main__":
    main()
