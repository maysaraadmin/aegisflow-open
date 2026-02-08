"""
Retry logic and error handling utilities
"""
import asyncio
import functools
import logging
from typing import Callable, Any, Optional, Type, Union
from datetime import datetime, timedelta
import random


class RetryError(Exception):
    """Custom exception for retry failures"""
    pass


def retry(
    max_attempts: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    max_delay: float = 60.0,
    jitter: bool = True,
    exceptions: tuple = (Exception,),
    on_retry: Optional[Callable] = None
):
    """Retry decorator with exponential backoff"""
    
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            last_exception = None
            current_delay = delay
            
            for attempt in range(max_attempts):
                try:
                    if asyncio.iscoroutinefunction(func):
                        return await func(*args, **kwargs)
                    else:
                        return func(*args, **kwargs)
                        
                except exceptions as e:
                    last_exception = e
                    
                    if attempt == max_attempts - 1:
                        # Last attempt, raise the exception
                        raise RetryError(
                            f"Function {func.__name__} failed after {max_attempts} attempts"
                        ) from e
                    
                    # Calculate delay with jitter
                    if jitter:
                        actual_delay = current_delay * (0.5 + random.random() * 0.5)
                    else:
                        actual_delay = current_delay
                    
                    # Call on_retry callback if provided
                    if on_retry:
                        try:
                            on_retry(e, attempt, actual_delay)
                        except Exception as callback_error:
                            logging.error(f"Retry callback error: {callback_error}")
                    
                    # Wait before retry
                    await asyncio.sleep(actual_delay)
                    
                    # Increase delay for next attempt
                    current_delay = min(current_delay * backoff, max_delay)
            
            # This should never be reached
            raise last_exception
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            last_exception = None
            current_delay = delay
            
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                        
                except exceptions as e:
                    last_exception = e
                    
                    if attempt == max_attempts - 1:
                        # Last attempt, raise the exception
                        raise RetryError(
                            f"Function {func.__name__} failed after {max_attempts} attempts"
                        ) from e
                    
                    # Calculate delay with jitter
                    if jitter:
                        actual_delay = current_delay * (0.5 + random.random() * 0.5)
                    else:
                        actual_delay = current_delay
                    
                    # Call on_retry callback if provided
                    if on_retry:
                        try:
                            on_retry(e, attempt, actual_delay)
                        except Exception as callback_error:
                            logging.error(f"Retry callback error: {callback_error}")
                    
                    # Wait before retry (for sync functions)
                    import time
                    time.sleep(actual_delay)
                    
                    # Increase delay for next attempt
                    current_delay = min(current_delay * backoff, max_delay)
            
            # This should never be reached
            raise last_exception
        
        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


class CircuitBreaker:
    """Circuit breaker pattern for handling failures"""
    
    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        expected_exception: Type[Exception] = Exception
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exception = expected_exception
        
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
        
        self.logger = logging.getLogger("utils.circuit_breaker")
    
    def __call__(self, func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            if self.state == "OPEN":
                if self._should_attempt_reset():
                    self.state = "HALF_OPEN"
                    self.logger.info("Circuit breaker transitioning to HALF_OPEN")
                else:
                    raise Exception("Circuit breaker is OPEN")
            
            try:
                if asyncio.iscoroutinefunction(func):
                    result = await func(*args, **kwargs)
                else:
                    result = func(*args, **kwargs)
                
                # Success - reset failure count
                if self.state == "HALF_OPEN":
                    self.state = "CLOSED"
                    self.failure_count = 0
                    self.logger.info("Circuit breaker reset to CLOSED")
                
                return result
                
            except self.expected_exception as e:
                self.failure_count += 1
                self.last_failure_time = datetime.utcnow()
                
                if self.failure_count >= self.failure_threshold:
                    self.state = "OPEN"
                    self.logger.warning(f"Circuit breaker opened after {self.failure_count} failures")
                
                raise e
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            if self.state == "OPEN":
                if self._should_attempt_reset():
                    self.state = "HALF_OPEN"
                    self.logger.info("Circuit breaker transitioning to HALF_OPEN")
                else:
                    raise Exception("Circuit breaker is OPEN")
            
            try:
                result = func(*args, **kwargs)
                
                # Success - reset failure count
                if self.state == "HALF_OPEN":
                    self.state = "CLOSED"
                    self.failure_count = 0
                    self.logger.info("Circuit breaker reset to CLOSED")
                
                return result
                
            except self.expected_exception as e:
                self.failure_count += 1
                self.last_failure_time = datetime.utcnow()
                
                if self.failure_count >= self.failure_threshold:
                    self.state = "OPEN"
                    self.logger.warning(f"Circuit breaker opened after {self.failure_count} failures")
                
                raise e
        
        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    def _should_attempt_reset(self) -> bool:
        """Check if circuit breaker should attempt reset"""
        if self.last_failure_time is None:
            return False
        
        time_since_last_failure = datetime.utcnow() - self.last_failure_time
        return time_since_last_failure.total_seconds() >= self.recovery_timeout
    
    def reset(self):
        """Manually reset the circuit breaker"""
        self.state = "CLOSED"
        self.failure_count = 0
        self.last_failure_time = None
        self.logger.info("Circuit breaker manually reset")


def timeout(seconds: float):
    """Timeout decorator for functions"""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            try:
                return await asyncio.wait_for(func(*args, **kwargs), timeout=seconds)
            except asyncio.TimeoutError:
                raise TimeoutError(f"Function {func.__name__} timed out after {seconds} seconds")
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            import signal
            
            def timeout_handler(signum, frame):
                raise TimeoutError(f"Function {func.__name__} timed out after {seconds} seconds")
            
            # Set the timeout handler
            signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(int(seconds))
            
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                signal.alarm(0)  # Cancel the alarm
        
        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


class RateLimiter:
    """Simple rate limiter"""
    
    def __init__(self, max_calls: int, time_window: float):
        self.max_calls = max_calls
        self.time_window = time_window
        self.calls = []
        self.logger = logging.getLogger("utils.rate_limiter")
    
    def __call__(self, func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            await self._wait_if_needed()
            
            try:
                if asyncio.iscoroutinefunction(func):
                    return await func(*args, **kwargs)
                else:
                    return func(*args, **kwargs)
            finally:
                self.calls.append(datetime.utcnow())
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            self._wait_if_needed_sync()
            
            try:
                result = func(*args, **kwargs)
                self.calls.append(datetime.utcnow())
                return result
            except Exception as e:
                raise e
        
        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    async def _wait_if_needed(self):
        """Wait if rate limit is exceeded"""
        now = datetime.utcnow()
        
        # Remove old calls outside the time window
        self.calls = [call_time for call_time in self.calls 
                     if (now - call_time).total_seconds() < self.time_window]
        
        if len(self.calls) >= self.max_calls:
            # Calculate wait time
            oldest_call = min(self.calls)
            wait_time = self.time_window - (now - oldest_call).total_seconds()
            
            if wait_time > 0:
                self.logger.info(f"Rate limit reached, waiting {wait_time:.2f} seconds")
                await asyncio.sleep(wait_time)
    
    def _wait_if_needed_sync(self):
        """Wait if rate limit is exceeded (synchronous)"""
        now = datetime.utcnow()
        
        # Remove old calls outside the time window
        self.calls = [call_time for call_time in self.calls 
                     if (now - call_time).total_seconds() < self.time_window]
        
        if len(self.calls) >= self.max_calls:
            # Calculate wait time
            oldest_call = min(self.calls)
            wait_time = self.time_window - (now - oldest_call).total_seconds()
            
            if wait_time > 0:
                self.logger.info(f"Rate limit reached, waiting {wait_time:.2f} seconds")
                import time
                time.sleep(wait_time)
