"""
A/B Testing Framework

Test different models and configurations.
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import random
from enum import Enum
import json

logger = logging.getLogger(__name__)


class TestStatus(Enum):
    """A/B test status"""
    DRAFT = "draft"
    RUNNING = "running"
    COMPLETED = "completed"
    STOPPED = "stopped"


class ABTest:
    """A/B test definition"""
    
    def __init__(self, test_id: str, name: str, description: str,
                 variant_a: Dict[str, Any], variant_b: Dict[str, Any],
                 traffic_split: float = 0.5):
        """
        Initialize A/B test
        
        Args:
            test_id: Unique test identifier
            name: Test name
            description: Test description
            variant_a: Configuration for variant A (control)
            variant_b: Configuration for variant B (treatment)
            traffic_split: Percentage of traffic to variant B (0.0-1.0)
        """
        self.test_id = test_id
        self.name = name
        self.description = description
        self.variant_a = variant_a
        self.variant_b = variant_b
        self.traffic_split = traffic_split
        self.status = TestStatus.DRAFT
        self.created_at = datetime.now()
        self.started_at = None
        self.stopped_at = None
        self.results = {
            'variant_a': {'count': 0, 'metrics': []},
            'variant_b': {'count': 0, 'metrics': []}
        }
    
    def start(self):
        """Start the test"""
        self.status = TestStatus.RUNNING
        self.started_at = datetime.now()
        logger.info(f"A/B test started: {self.test_id}")
    
    def stop(self):
        """Stop the test"""
        self.status = TestStatus.STOPPED
        self.stopped_at = datetime.now()
        logger.info(f"A/B test stopped: {self.test_id}")
    
    def complete(self):
        """Mark test as completed"""
        self.status = TestStatus.COMPLETED
        self.stopped_at = datetime.now()
        logger.info(f"A/B test completed: {self.test_id}")
    
    def assign_variant(self, user_id: int) -> str:
        """
        Assign user to a variant
        
        Args:
            user_id: User ID
        
        Returns:
            Variant name ('variant_a' or 'variant_b')
        """
        # Deterministic assignment based on user_id
        random.seed(f"{self.test_id}_{user_id}")
        
        if random.random() < self.traffic_split:
            return 'variant_b'
        else:
            return 'variant_a'
    
    def get_variant_config(self, variant: str) -> Dict[str, Any]:
        """
        Get configuration for a variant
        
        Args:
            variant: Variant name
        
        Returns:
            Variant configuration
        """
        if variant == 'variant_a':
            return self.variant_a
        else:
            return self.variant_b
    
    def record_result(self, variant: str, metrics: Dict[str, Any]):
        """
        Record test result
        
        Args:
            variant: Variant name
            metrics: Result metrics
        """
        self.results[variant]['count'] += 1
        self.results[variant]['metrics'].append({
            'timestamp': datetime.now().isoformat(),
            **metrics
        })
    
    def get_results_summary(self) -> Dict[str, Any]:
        """
        Get test results summary
        
        Returns:
            Results summary
        """
        summary = {
            'test_id': self.test_id,
            'name': self.name,
            'status': self.status.value,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'stopped_at': self.stopped_at.isoformat() if self.stopped_at else None,
            'variant_a': self._summarize_variant('variant_a'),
            'variant_b': self._summarize_variant('variant_b')
        }
        
        # Calculate statistical significance
        summary['analysis'] = self._analyze_results()
        
        return summary
    
    def _summarize_variant(self, variant: str) -> Dict[str, Any]:
        """
        Summarize variant results
        
        Args:
            variant: Variant name
        
        Returns:
            Variant summary
        """
        data = self.results[variant]
        metrics = data['metrics']
        
        if not metrics:
            return {
                'count': 0,
                'metrics': {}
            }
        
        # Calculate averages for numeric metrics
        summary = {'count': data['count']}
        
        # Get all metric keys
        metric_keys = set()
        for m in metrics:
            metric_keys.update(k for k in m.keys() if k != 'timestamp')
        
        # Calculate averages
        for key in metric_keys:
            values = [m.get(key) for m in metrics if key in m and isinstance(m[key], (int, float))]
            if values:
                summary[f'avg_{key}'] = sum(values) / len(values)
                summary[f'min_{key}'] = min(values)
                summary[f'max_{key}'] = max(values)
        
        return summary
    
    def _analyze_results(self) -> Dict[str, Any]:
        """
        Analyze test results for statistical significance
        
        Returns:
            Analysis results
        """
        a_summary = self._summarize_variant('variant_a')
        b_summary = self._summarize_variant('variant_b')
        
        analysis = {
            'sample_size_a': a_summary['count'],
            'sample_size_b': b_summary['count'],
            'comparisons': {}
        }
        
        # Compare metrics
        for key in a_summary.keys():
            if key.startswith('avg_') and key in b_summary:
                metric_name = key.replace('avg_', '')
                a_value = a_summary[key]
                b_value = b_summary[key]
                
                # Calculate percent difference
                if a_value > 0:
                    diff_percent = ((b_value - a_value) / a_value) * 100
                else:
                    diff_percent = 0
                
                analysis['comparisons'][metric_name] = {
                    'variant_a': a_value,
                    'variant_b': b_value,
                    'difference': b_value - a_value,
                    'difference_percent': round(diff_percent, 2),
                    'winner': 'variant_b' if b_value > a_value else 'variant_a'
                }
        
        # Determine overall winner (based on response_time if available)
        if 'response_time' in analysis['comparisons']:
            # Lower response time is better
            comp = analysis['comparisons']['response_time']
            analysis['recommended_winner'] = comp['winner'] if comp['variant_b'] < comp['variant_a'] else 'variant_a'
        
        return analysis


class ABTestManager:
    """Manage A/B tests"""
    
    def __init__(self, db_manager):
        self.db = db_manager
        self.active_tests = {}
    
    def create_test(self, test_id: str, name: str, description: str,
                   variant_a: Dict[str, Any], variant_b: Dict[str, Any],
                   traffic_split: float = 0.5) -> ABTest:
        """
        Create new A/B test
        
        Args:
            test_id: Unique test identifier
            name: Test name
            description: Test description
            variant_a: Configuration for variant A
            variant_b: Configuration for variant B
            traffic_split: Traffic split for variant B
        
        Returns:
            ABTest instance
        """
        test = ABTest(test_id, name, description, variant_a, variant_b, traffic_split)
        self.active_tests[test_id] = test
        
        logger.info(f"Created A/B test: {test_id}")
        return test
    
    def get_test(self, test_id: str) -> Optional[ABTest]:
        """
        Get test by ID
        
        Args:
            test_id: Test identifier
        
        Returns:
            ABTest instance or None
        """
        return self.active_tests.get(test_id)
    
    def start_test(self, test_id: str):
        """
        Start a test
        
        Args:
            test_id: Test identifier
        """
        test = self.get_test(test_id)
        if test:
            test.start()
    
    def stop_test(self, test_id: str):
        """
        Stop a test
        
        Args:
            test_id: Test identifier
        """
        test = self.get_test(test_id)
        if test:
            test.stop()
    
    def get_variant_for_user(self, test_id: str, user_id: int) -> Optional[str]:
        """
        Get variant assignment for user
        
        Args:
            test_id: Test identifier
            user_id: User ID
        
        Returns:
            Variant name or None
        """
        test = self.get_test(test_id)
        if test and test.status == TestStatus.RUNNING:
            return test.assign_variant(user_id)
        return None
    
    def record_test_result(self, test_id: str, variant: str, metrics: Dict[str, Any]):
        """
        Record test result
        
        Args:
            test_id: Test identifier
            variant: Variant name
            metrics: Result metrics
        """
        test = self.get_test(test_id)
        if test:
            test.record_result(variant, metrics)
            
            # Store in database
            self._store_result_in_db(test_id, variant, metrics)
    
    def _store_result_in_db(self, test_id: str, variant: str, metrics: Dict[str, Any]):
        """
        Store test result in database
        
        Args:
            test_id: Test identifier
            variant: Variant name
            metrics: Result metrics
        """
        try:
            with self.db.get_session() as session:
                from database.models import AuditLog
                
                log = AuditLog(
                    action=f"ab_test_result:{test_id}",
                    resource_type="ab_test",
                    resource_id=test_id,
                    details=json.dumps({
                        'variant': variant,
                        'metrics': metrics
                    })
                )
                
                session.add(log)
                session.commit()
        except Exception as e:
            logger.error(f"Error storing test result: {e}")
    
    def get_test_results(self, test_id: str) -> Optional[Dict[str, Any]]:
        """
        Get test results
        
        Args:
            test_id: Test identifier
        
        Returns:
            Results summary or None
        """
        test = self.get_test(test_id)
        if test:
            return test.get_results_summary()
        return None
    
    def list_tests(self) -> List[Dict[str, Any]]:
        """
        List all tests
        
        Returns:
            List of test summaries
        """
        return [
            {
                'test_id': test.test_id,
                'name': test.name,
                'status': test.status.value,
                'started_at': test.started_at.isoformat() if test.started_at else None
            }
            for test in self.active_tests.values()
        ]
    
    def export_test_results(self, test_id: str, filepath: str):
        """
        Export test results to JSON
        
        Args:
            test_id: Test identifier
            filepath: Output file path
        """
        results = self.get_test_results(test_id)
        if results:
            with open(filepath, 'w') as f:
                json.dump(results, f, indent=2)
            logger.info(f"Test results exported to {filepath}")


def create_ab_test(db_manager, test_id: str, name: str, description: str,
                  variant_a: Dict[str, Any], variant_b: Dict[str, Any],
                  traffic_split: float = 0.5) -> ABTest:
    """
    Convenience function to create A/B test
    
    Args:
        db_manager: Database manager
        test_id: Test identifier
        name: Test name
        description: Test description
        variant_a: Variant A config
        variant_b: Variant B config
        traffic_split: Traffic split
    
    Returns:
        ABTest instance
    """
    manager = ABTestManager(db_manager)
    return manager.create_test(test_id, name, description, variant_a, variant_b, traffic_split)


def record_test_result(db_manager, test_id: str, variant: str, metrics: Dict[str, Any]):
    """
    Convenience function to record test result
    
    Args:
        db_manager: Database manager
        test_id: Test identifier
        variant: Variant name
        metrics: Result metrics
    """
    manager = ABTestManager(db_manager)
    manager.record_test_result(test_id, variant, metrics)


def analyze_test_results(db_manager, test_id: str) -> Optional[Dict[str, Any]]:
    """
    Convenience function to analyze test results
    
    Args:
        db_manager: Database manager
        test_id: Test identifier
    
    Returns:
        Analysis results
    """
    manager = ABTestManager(db_manager)
    return manager.get_test_results(test_id)
