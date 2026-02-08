"""
MinIO client for S3-compatible object storage
100% open source alternative to AWS S3
"""
from minio import Minio
from minio.error import S3Error
import io
import json
from datetime import datetime
from typing import Optional, Union, BinaryIO
import logging

from ..config.settings import settings


class MinioManager:
    """Open source S3-compatible storage manager"""
    
    def __init__(self):
        self.logger = logging.getLogger("storage.minio")
        self.client = Minio(
            endpoint=settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY or "minioadmin",
            secret_key=settings.MINIO_SECRET_KEY or "minioadmin",
            secure=settings.MINIO_SECURE
        )
        
        # Ensure buckets exist
        self._ensure_buckets()
    
    def _ensure_buckets(self):
        """Create necessary buckets if they don't exist"""
        buckets = ["tickets-raw", "tickets-processed", "finance-data", "logs"]
        
        for bucket in buckets:
            if not self.client.bucket_exists(bucket):
                self.client.make_bucket(bucket)
                self.logger.info(f"Created bucket: {bucket}")
    
    def upload_json(self, bucket: str, object_name: str, data: dict) -> bool:
        """Upload JSON data to MinIO"""
        try:
            json_data = json.dumps(data, indent=2, default=str).encode('utf-8')
            data_stream = io.BytesIO(json_data)
            
            self.client.put_object(
                bucket_name=bucket,
                object_name=object_name,
                data=data_stream,
                length=len(json_data),
                content_type='application/json'
            )
            self.logger.info(f"Uploaded JSON to {bucket}/{object_name}")
            return True
            
        except S3Error as e:
            self.logger.error(f"MinIO upload error: {e}")
            return False
    
    def download_json(self, bucket: str, object_name: str) -> Optional[dict]:
        """Download JSON data from MinIO"""
        try:
            response = self.client.get_object(bucket, object_name)
            data = json.loads(response.read().decode('utf-8'))
            response.close()
            response.release_conn()
            self.logger.info(f"Downloaded JSON from {bucket}/{object_name}")
            return data
            
        except S3Error as e:
            self.logger.error(f"MinIO download error: {e}")
            return None
    
    def store_ticket_data(self, source: str, tickets: list, date: datetime = None):
        """Store ticket data with organized structure"""
        if date is None:
            date = datetime.utcnow()
        
        # Create path: tickets-raw/source/2024/01/15/data.json
        path = f"{source}/{date.year}/{date.month:02d}/{date.day:02d}/data.json"
        
        data = {
            "source": source,
            "extracted_at": date.isoformat(),
            "count": len(tickets),
            "tickets": tickets
        }
        
        return self.upload_json("tickets-raw", path, data)
    
    def list_files(self, bucket: str, prefix: str = "") -> list:
        """List files in a bucket with prefix"""
        try:
            objects = self.client.list_objects(bucket, prefix=prefix, recursive=True)
            return [obj.object_name for obj in objects]
        except S3Error as e:
            self.logger.error(f"MinIO list error: {e}")
            return []
    
    def generate_presigned_url(self, bucket: str, object_name: str, 
                              expires_hours: int = 24) -> Optional[str]:
        """Generate presigned URL for temporary access"""
        try:
            from datetime import timedelta
            return self.client.presigned_get_object(
                bucket,
                object_name,
                expires=timedelta(hours=expires_hours)
            )
        except S3Error as e:
            self.logger.error(f"MinIO presigned URL error: {e}")
            return None
    
    def upload_file(self, bucket: str, object_name: str, file_path: str) -> bool:
        """Upload a file to MinIO"""
        try:
            self.client.fput_object(bucket, object_name, file_path)
            self.logger.info(f"Uploaded file to {bucket}/{object_name}")
            return True
        except S3Error as e:
            self.logger.error(f"MinIO file upload error: {e}")
            return False
    
    def download_file(self, bucket: str, object_name: str, file_path: str) -> bool:
        """Download a file from MinIO"""
        try:
            self.client.fget_object(bucket, object_name, file_path)
            self.logger.info(f"Downloaded file from {bucket}/{object_name}")
            return True
        except S3Error as e:
            self.logger.error(f"MinIO file download error: {e}")
            return False
    
    def delete_object(self, bucket: str, object_name: str) -> bool:
        """Delete an object from MinIO"""
        try:
            self.client.remove_object(bucket, object_name)
            self.logger.info(f"Deleted object {bucket}/{object_name}")
            return True
        except S3Error as e:
            self.logger.error(f"MinIO delete error: {e}")
            return False
    
    def get_object_info(self, bucket: str, object_name: str) -> Optional[dict]:
        """Get object metadata"""
        try:
            stat = self.client.stat_object(bucket, object_name)
            return {
                "size": stat.size,
                "last_modified": stat.last_modified,
                "etag": stat.etag,
                "content_type": stat.content_type
            }
        except S3Error as e:
            self.logger.error(f"MinIO stat error: {e}")
            return None
    
    def copy_object(self, source_bucket: str, source_object: str, 
                   dest_bucket: str, dest_object: str) -> bool:
        """Copy an object between buckets"""
        try:
            self.client.copy_object(
                dest_bucket, dest_object,
                f"{source_bucket}/{source_object}"
            )
            self.logger.info(f"Copied {source_bucket}/{source_object} to {dest_bucket}/{dest_object}")
            return True
        except S3Error as e:
            self.logger.error(f"MinIO copy error: {e}")
            return False
