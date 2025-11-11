"""
Security Utilities

File validation, virus scanning, content filtering, and security checks.
"""
import os
import hashlib
import mimetypes
import logging
import re
from typing import List, Optional, Tuple
from pathlib import Path

from core.exceptions import (
    InvalidFileTypeError,
    FileSizeLimitError,
    MaliciousContentError,
    ValidationError
)

logger = logging.getLogger(__name__)


# Allowed file types and extensions
ALLOWED_FILE_TYPES = {
    'application/pdf': ['.pdf'],
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
    'application/msword': ['.doc'],
    'text/plain': ['.txt'],
    'text/markdown': ['.md'],
    'application/vnd.openxmlformats-officedocument.presentationml.presentation': ['.pptx'],
    'application/vnd.ms-powerpoint': ['.ppt'],
}

# Dangerous file extensions
DANGEROUS_EXTENSIONS = [
    '.exe', '.bat', '.cmd', '.com', '.pif', '.scr',
    '.vbs', '.js', '.jar', '.msi', '.app', '.deb', '.rpm',
    '.sh', '.bash', '.ps1', '.psm1',
]

# Maximum file sizes (in bytes)
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
MAX_FILE_SIZE_FREE_TIER = 10 * 1024 * 1024  # 10MB

# Suspicious patterns in filenames
SUSPICIOUS_PATTERNS = [
    r'\.\./',  # Path traversal
    r'\.{2,}',  # Multiple dots
    r'[<>:"|?*]',  # Invalid characters
    r'^\.ht',  # Hidden files (.htaccess, etc.)
]

# Content security patterns
MALICIOUS_PATTERNS = [
    r'<script[^>]*>.*?</script>',  # XSS
    r'javascript:',  # JavaScript protocol
    r'on\w+\s*=',  # Event handlers
    r'eval\s*\(',  # Eval
    r'exec\s*\(',  # Exec
]


class FileValidator:
    """Validate uploaded files for security"""
    
    def __init__(self):
        self.allowed_types = ALLOWED_FILE_TYPES
        self.dangerous_extensions = DANGEROUS_EXTENSIONS
        self.max_file_size = MAX_FILE_SIZE
    
    def validate_file(
        self,
        file_path: str,
        max_size: Optional[int] = None,
        tier: str = "free"
    ) -> Tuple[bool, str]:
        """
        Validate file for security and compliance
        
        Args:
            file_path: Path to file
            max_size: Maximum file size override
            tier: Organization tier
        
        Returns:
            (is_valid, mime_type)
        
        Raises:
            InvalidFileTypeError: If file type not allowed
            FileSizeLimitError: If file too large
            MaliciousContentError: If malicious content detected
        """
        # Check file exists
        if not os.path.exists(file_path):
            raise ValidationError("File does not exist")
        
        # Validate filename
        self.validate_filename(os.path.basename(file_path))
        
        # Validate file size
        file_size = os.path.getsize(file_path)
        max_allowed = max_size or (
            MAX_FILE_SIZE_FREE_TIER if tier == "free" else MAX_FILE_SIZE
        )
        
        if file_size > max_allowed:
            raise FileSizeLimitError(file_size, max_allowed)
        
        # Validate file type
        mime_type = self.get_mime_type(file_path)
        
        if not self.is_allowed_type(mime_type, file_path):
            allowed = list(self.allowed_types.keys())
            raise InvalidFileTypeError(mime_type, allowed)
        
        # Check for dangerous content
        self.scan_content(file_path)
        
        logger.info(f"File validated: {file_path} ({mime_type}, {file_size} bytes)")
        
        return True, mime_type
    
    def validate_filename(self, filename: str):
        """
        Validate filename for security
        
        Args:
            filename: Filename to validate
        
        Raises:
            MaliciousContentError: If filename is suspicious
        """
        # Check for suspicious patterns
        for pattern in SUSPICIOUS_PATTERNS:
            if re.search(pattern, filename):
                raise MaliciousContentError(f"Suspicious filename pattern: {pattern}")
        
        # Check for dangerous extensions
        ext = Path(filename).suffix.lower()
        if ext in self.dangerous_extensions:
            raise MaliciousContentError(f"Dangerous file extension: {ext}")
        
        # Check filename length
        if len(filename) > 255:
            raise ValidationError("Filename too long (max 255 characters)")
    
    def get_mime_type(self, file_path: str) -> str:
        """Get MIME type of file"""
        mime_type, _ = mimetypes.guess_type(file_path)
        
        if mime_type is None:
            # Try to detect from file extension
            ext = Path(file_path).suffix.lower()
            
            for mime, extensions in self.allowed_types.items():
                if ext in extensions:
                    return mime
            
            return "application/octet-stream"
        
        return mime_type
    
    def is_allowed_type(self, mime_type: str, file_path: str) -> bool:
        """Check if MIME type is allowed"""
        # Check MIME type
        if mime_type in self.allowed_types:
            return True
        
        # Check extension as fallback
        ext = Path(file_path).suffix.lower()
        
        for allowed_mime, extensions in self.allowed_types.items():
            if ext in extensions:
                return True
        
        return False
    
    def scan_content(self, file_path: str):
        """
        Scan file content for malicious patterns
        
        Args:
            file_path: Path to file
        
        Raises:
            MaliciousContentError: If malicious content detected
        """
        try:
            # Read file in binary mode
            with open(file_path, 'rb') as f:
                content = f.read()
            
            # Convert to string for pattern matching
            try:
                text_content = content.decode('utf-8', errors='ignore')
            except:
                # Binary file, skip content scan
                return
            
            # Check for malicious patterns
            for pattern in MALICIOUS_PATTERNS:
                if re.search(pattern, text_content, re.IGNORECASE):
                    raise MaliciousContentError(f"Malicious pattern detected: {pattern}")
        
        except MaliciousContentError:
            raise
        except Exception as e:
            logger.warning(f"Error scanning file content: {e}")


class VirusScanner:
    """
    Virus scanning integration
    
    Integrates with ClamAV or VirusTotal for virus scanning.
    """
    
    def __init__(self, scanner_type: str = "clamav"):
        """
        Initialize virus scanner
        
        Args:
            scanner_type: Scanner type (clamav, virustotal, none)
        """
        self.scanner_type = scanner_type
        self.enabled = scanner_type != "none"
    
    def scan_file(self, file_path: str) -> Tuple[bool, Optional[str]]:
        """
        Scan file for viruses
        
        Args:
            file_path: Path to file
        
        Returns:
            (is_clean, threat_name)
        
        Raises:
            MaliciousContentError: If virus detected
        """
        if not self.enabled:
            logger.debug("Virus scanning disabled")
            return True, None
        
        if self.scanner_type == "clamav":
            return self._scan_with_clamav(file_path)
        elif self.scanner_type == "virustotal":
            return self._scan_with_virustotal(file_path)
        else:
            logger.warning(f"Unknown scanner type: {self.scanner_type}")
            return True, None
    
    def _scan_with_clamav(self, file_path: str) -> Tuple[bool, Optional[str]]:
        """Scan with ClamAV"""
        try:
            import pyclamd
            
            # Connect to ClamAV daemon
            cd = pyclamd.ClamdUnixSocket()
            
            # Scan file
            result = cd.scan_file(file_path)
            
            if result is None:
                # Clean
                return True, None
            else:
                # Virus detected
                threat = result[file_path][1] if file_path in result else "Unknown"
                raise MaliciousContentError(f"Virus detected: {threat}")
        
        except ImportError:
            logger.warning("pyclamd not installed, skipping virus scan")
            return True, None
        
        except Exception as e:
            logger.error(f"ClamAV scan error: {e}")
            # Fail open (allow file) or fail closed (block file)?
            # For security, fail closed in production
            raise MaliciousContentError(f"Unable to scan file: {e}")
    
    def _scan_with_virustotal(self, file_path: str) -> Tuple[bool, Optional[str]]:
        """Scan with VirusTotal"""
        try:
            # This requires VirusTotal API key
            # For demo purposes, return clean
            logger.info("VirusTotal scanning not implemented (requires API key)")
            return True, None
        
        except Exception as e:
            logger.error(f"VirusTotal scan error: {e}")
            return True, None


class ContentFilter:
    """Filter and sanitize content"""
    
    # Profanity and offensive content patterns
    OFFENSIVE_PATTERNS = [
        # Add offensive words/patterns as needed
        # This is a minimal example
    ]
    
    # PII patterns
    PII_PATTERNS = {
        'email': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        'ssn': r'\b\d{3}-\d{2}-\d{4}\b',
        'credit_card': r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b',
        'phone': r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
    }
    
    def filter_offensive_content(self, text: str, strict: bool = False) -> str:
        """
        Filter offensive content
        
        Args:
            text: Text to filter
            strict: Use strict filtering
        
        Returns:
            Filtered text
        """
        filtered = text
        
        for pattern in self.OFFENSIVE_PATTERNS:
            if strict:
                # Remove offensive content
                filtered = re.sub(pattern, '[FILTERED]', filtered, flags=re.IGNORECASE)
            else:
                # Just log
                if re.search(pattern, filtered, re.IGNORECASE):
                    logger.warning(f"Offensive content detected: {pattern}")
        
        return filtered
    
    def detect_pii(self, text: str) -> dict:
        """
        Detect PII in text
        
        Args:
            text: Text to scan
        
        Returns:
            Dictionary of detected PII types
        """
        detected = {}
        
        for pii_type, pattern in self.PII_PATTERNS.items():
            matches = re.findall(pattern, text)
            if matches:
                detected[pii_type] = len(matches)
                logger.info(f"Detected {len(matches)} {pii_type} patterns")
        
        return detected
    
    def sanitize_text(self, text: str, remove_pii: bool = False) -> str:
        """
        Sanitize text
        
        Args:
            text: Text to sanitize
            remove_pii: Whether to remove PII
        
        Returns:
            Sanitized text
        """
        sanitized = text
        
        # Remove HTML tags
        sanitized = re.sub(r'<[^>]+>', '', sanitized)
        
        # Remove malicious scripts
        for pattern in MALICIOUS_PATTERNS:
            sanitized = re.sub(pattern, '', sanitized, flags=re.IGNORECASE)
        
        # Remove PII if requested
        if remove_pii:
            for pii_type, pattern in self.PII_PATTERNS.items():
                sanitized = re.sub(pattern, f'[{pii_type.upper()}]', sanitized)
        
        return sanitized


def calculate_file_hash(file_path: str, algorithm: str = "sha256") -> str:
    """
    Calculate file hash
    
    Args:
        file_path: Path to file
        algorithm: Hash algorithm (md5, sha1, sha256)
    
    Returns:
        File hash
    """
    hash_func = hashlib.new(algorithm)
    
    with open(file_path, 'rb') as f:
        while chunk := f.read(8192):
            hash_func.update(chunk)
    
    return hash_func.hexdigest()


# Global instances
file_validator = FileValidator()
virus_scanner = VirusScanner(scanner_type="none")  # Disable by default
content_filter = ContentFilter()
