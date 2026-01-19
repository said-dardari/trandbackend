import threading
import time
from datetime import datetime, date
from models import Challenge, db
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BackgroundService:
    """
    Background service that runs periodic tasks like rule evaluation
    """
    
    def __init__(self, app=None):
        # We'll import TradingEngine inside the methods to avoid circular imports
        self.running = False
        self.thread = None
        self.app = app
        
    def start_background_service(self):
        """
        Start the background service in a separate thread
        """
        if not self.running:
            self.running = True
            self.thread = threading.Thread(target=self._run_background_tasks, daemon=True)
            self.thread.start()
            logger.info("Background service started")
    
    def stop_background_service(self):
        """
        Stop the background service
        """
        self.running = False
        if self.thread:
            self.thread.join()
        logger.info("Background service stopped")
    
    def _run_background_tasks(self):
        """
        Main loop for background tasks
        """
        while self.running:
            try:
                # Run rule evaluation for active challenges
                self._evaluate_active_challenges()
                
                # Wait for 60 seconds before next evaluation
                # In a real application, this could be configurable
                for _ in range(60):
                    if not self.running:
                        break
                    time.sleep(1)
                    
            except Exception as e:
                logger.error(f"Error in background service: {str(e)}")
                # Wait a bit before retrying to avoid rapid error loops
                time.sleep(10)
    
    def _evaluate_active_challenges(self):
        """
        Evaluate rules for all active challenges
        """
        try:
            # Import here to avoid circular imports
            from .trading_engine import TradingEngine
            trading_engine = TradingEngine()
            
            # Run within application context for all DB operations
            if self.app:
                with self.app.app_context():
                    active_challenges = Challenge.query.filter_by(status='active').all()
                    
                    evaluated_count = 0
                    for challenge in active_challenges:
                        try:
                            result = trading_engine.evaluate_rules(challenge.id)
                            
                            if result['success']:
                                evaluated_count += 1
                                logger.info(f"Evaluated challenge {challenge.id}: {result.get('status', 'active')}")
                                
                                if result.get('status') in ['failed', 'completed']:
                                    logger.info(f"Challenge {challenge.id} status changed to {result['status']}: {result.get('reason', '')}")
                            else:
                                logger.error(f"Failed to evaluate challenge {challenge.id}: {result.get('error', 'Unknown error')}")
                                
                        except Exception as e:
                            logger.error(f"Error evaluating challenge {challenge.id}: {str(e)}")
                    
                    if evaluated_count > 0:
                        logger.info(f"Background evaluation completed for {evaluated_count} challenges")
            else:
                logger.error("No Flask app context available for background evaluation")
                
        except Exception as e:
            logger.error(f"Error in active challenges evaluation: {str(e)}")

    def evaluate_single_challenge(self, challenge_id):
        """
        Evaluate rules for a specific challenge
        
        Args:
            challenge_id: ID of the challenge to evaluate
        
        Returns:
            Result of the evaluation
        """
        try:
            # Import here to avoid circular imports
            from .trading_engine import TradingEngine
            trading_engine = TradingEngine()
            
            result = trading_engine.evaluate_rules(challenge_id)
            logger.info(f"Manual evaluation for challenge {challenge_id}: {result.get('status', 'unknown')}")
            return result
        except Exception as e:
            logger.error(f"Error in manual evaluation for challenge {challenge_id}: {str(e)}")
            return {'success': False, 'error': str(e)}

# Global background service instance
background_service = BackgroundService()

def start_background_services():
    """
    Start all background services when the application starts
    """
    background_service.start_background_service()

def stop_background_services():
    """
    Stop all background services when the application stops
    """
    background_service.stop_background_service()
