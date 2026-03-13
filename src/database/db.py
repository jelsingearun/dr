
import os
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
from dotenv import load_dotenv
from src.utils.logger import get_logger
import hashlib

# Load env variables
load_dotenv()
logger = get_logger()

class Database:
    def __init__(self):
        self.client = None
        self.db = None
        self.users = None
        self.history = None
        self.url = os.getenv("MONGODB_URL", "mongodb://localhost:27017/")
        self.db_name = os.getenv("DB_NAME", "drowsiness_detection_db")

    def connect(self):
        """Establish connection to MongoDB"""
        try:
            # Set a low timeout to fail fast if DB is down (e.g., 3 seconds)
            self.client = MongoClient(self.url, serverSelectionTimeoutMS=3000)
            
            # Check connection
            self.client.admin.command('ping')
            
            self.db = self.client[self.db_name]
            self.users = self.db['users']
            self.history = self.db['session_history']
            
            logger.info(f"✅ Connected to MongoDB: {self.db_name}")
            return True
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.error(f"❌ MongoDB Connection Failed: {e}")
            logger.warning("   Ensure MongoDB is running locally or check connection string.")
            return False

    def hash_password(self, password):
        """Simple SHA-256 hashing"""
        return hashlib.sha256(password.encode()).hexdigest()

    def create_user(self, email, password, name):
        """Register a new user"""
        if self.users is None: return False, "Database not connected"
        
        if self.users.find_one({"email": email}):
            return False, "User already exists"
        
        user = {
            "email": email,
            "password": self.hash_password(password),
            "name": name,
            "role": "user",
            "created_at": None # Could add timestamp
        }
        try:
            self.users.insert_one(user)
            return True, "User created successfully"
        except Exception as e:
            logger.error(f"Error creating user: {e}")
            return False, str(e)

    def verify_user(self, email, password):
        """Verify login credentials"""
        if self.users is None: return False, None
        
        user = self.users.find_one({"email": email})
        if user and user["password"] == self.hash_password(password):
            return True, user
        return False, None

    def save_history(self, snapshot):
        """Save a session snapshot to MongoDB"""
        if self.history is None: return False
        try:
            self.history.insert_one(snapshot)
            return True
        except Exception as e:
            logger.error(f"Error saving history: {e}")
            return False

    def get_history(self, limit=100):
        """Retrieve recent session history"""
        if self.history is None: return []
        try:
            cursor = self.history.find().sort("timestamp", -1).limit(limit)
            results = list(cursor)
            # Remove MongoDB _id before returning to frontend
            for res in results:
                res.pop("_id", None)
            return sorted(results, key=lambda x: x["timestamp"])
        except Exception as e:
            logger.error(f"Error retrieving history: {e}")
            return []

    def clear_history(self):
        """Clear session history (used on hard reset)"""
        if self.history is None: return False
        try:
            self.history.delete_many({})
            return True
        except Exception as e:
            logger.error(f"Error clearing history: {e}")
            return False

# Singleton instance
db_instance = Database()
