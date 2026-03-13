
import sys
import unittest
from unittest.mock import MagicMock, patch
import os
from pathlib import Path

# Mock modules that might not be installed or need hardware
sys.modules['tensorflow'] = MagicMock()
sys.modules['cv2'] = MagicMock()
sys.modules['dlib'] = MagicMock()
sys.modules['pygame'] = MagicMock()
sys.modules['mediapipe'] = MagicMock()

# Add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

# Import classes to test (after mocking)
# We need to mock get_logger since it's used at module level
with patch('src.utils.logger.get_logger') as mock_logger:
    from src.model.model_loader import ModelLoader
    from src.model.predictor import Predictor

class TestCNNLSTMFallback(unittest.TestCase):

    def setUp(self):
        self.mock_model = MagicMock()
        self.cfg = {
            "ear_threshold": 0.25,
            "head_pitch_threshold_deg": 20,
            "perclos_threshold": 0.2,
            "heuristic_drowsy_frames": 10
        }

    @patch('os.getenv')
    @patch('pathlib.Path.exists')
    @patch('tensorflow.keras.models.load_model')
    def test_heuristic_priority_drowsy(self, mock_load_model, mock_path_exists, mock_getenv):
        """Test that if Heuristic detects DROWSY, Model is skipped even if enabled"""
        mock_getenv.side_effect = lambda key, default=None: "true" if key == "ENABLE_CNN_LSTM_FALLBACK" else default
        mock_path_exists.return_value = True
        mock_load_model.return_value = self.mock_model

        loader = ModelLoader(Path("models"), "drowsiness_model.h5")
        predictor = Predictor(loader, self.cfg)
        
        # Mock buffer: Low EAR -> Heuristic should start detecting DROWSY
        # With perclos > threshold (0.2), heuristic prob starts at 0.5 -> DROWSY
        mock_buffer = MagicMock()
        mock_buffer.full.return_value = True
        # IMPORTANT: as_sequence returns a list of items. Each item is [ear, pitch, closed]
        # We need 30 items.
        mock_buffer.as_sequence.return_value = [[0.1, 0, 1]] * 30 # Low EAR (0.1 < 0.25), Closed (1)
        
        # Debugging: Print what the predictor sees
        # (in real code we can't easily print from here without modifying source, but we can verify our assumptions)
        # ear_threshold is 0.25. 0.1 is less.
        # heuristic_drowsy_frames is 10. 30 is greater.
        
        status, prob = predictor.predict(mock_buffer, 0.5) 
        print(f"DEBUG: Status={status}, Prob={prob}")
        
        # Verify: Heuristic detected DROWSY, Model NOT called
        self.assertEqual(status, "DROWSY", f"Expected DROWSY but got {status} with prob {prob}")
        self.assertTrue(prob >= 0.4)
        self.mock_model.predict.assert_not_called()

    @patch('os.getenv')
    @patch('pathlib.Path.exists')
    @patch('tensorflow.keras.models.load_model')
    def test_fallback_when_heuristic_alert(self, mock_load_model, mock_path_exists, mock_getenv):
        """Test that if Heuristic says ALERT, Model is called and its result is used"""
        mock_getenv.side_effect = lambda key, default=None: "true" if key == "ENABLE_CNN_LSTM_FALLBACK" else default
        mock_path_exists.return_value = True
        mock_load_model.return_value = self.mock_model

        loader = ModelLoader(Path("models"), "drowsiness_model.h5")
        predictor = Predictor(loader, self.cfg)
        
        # Mock buffer: High EAR -> Heuristic says ALERT
        # Perclos 0.0 -> prob 0.0
        mock_buffer = MagicMock()
        mock_buffer.full.return_value = True
        mock_buffer.as_sequence.return_value = [[0.4, 0, 0]] * 30 
        
        # Mock Model to return DROWSY
        self.mock_model.predict.return_value = [[0.9]] 

        # Call predict 3 times to satisfy persistence logic (streak >= 3)
        for _ in range(3):
             status, prob = predictor.predict(mock_buffer, 0.0) 
        
        # Verify: Heuristic passed, Model called, returned DROWSY
        self.assertEqual(status, "DROWSY")
        self.assertEqual(prob, 0.9)
        self.mock_model.predict.assert_called()

    @patch('os.getenv')
    def test_predictor_flag_initialization(self, mock_getenv):
        # Test 1: Enabled
        mock_getenv.return_value = "true"
        predictor = Predictor(MagicMock(), self.cfg)
        self.assertTrue(predictor._use_model)

        # Test 2: Disabled
        mock_getenv.return_value = "false"
        predictor = Predictor(MagicMock(), self.cfg)
        self.assertFalse(predictor._use_model)

if __name__ == '__main__':
    unittest.main()
