"""
Telegram User Account - Flask API

Two endpoints:
1. POST /send-message - Send message to a recipient
2. POST /test-message - Test API connection

Installation:
    pip install telethon python-dotenv flask flask-cors nest-asyncio
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from telethon import TelegramClient
import os
from dotenv import load_dotenv
import asyncio
from threading import Thread
from concurrent.futures import Future

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app)

# Telegram credentials
API_ID = os.getenv('API_ID')
API_HASH = os.getenv('API_HASH')

# Global client and event loop
client = None
loop = None
loop_thread = None


def start_event_loop():
    """Start a persistent event loop in a background thread"""
    global loop
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_forever()


def get_event_loop():
    """Get or create the background event loop"""
    global loop, loop_thread
    if loop is None or not loop.is_running():
        loop_thread = Thread(target=start_event_loop, daemon=True)
        loop_thread.start()
        # Wait a bit for the loop to start
        import time
        time.sleep(0.1)
    return loop


def run_async(coro):
    """Run async function in the persistent event loop"""
    loop = get_event_loop()
    future = asyncio.run_coroutine_threadsafe(coro, loop)
    return future.result()


async def get_client():
    """Get or create Telegram client"""
    global client
    if client is None:
        print("Creating new Telegram client...")
        client = TelegramClient(
            'session_name', 
            API_ID, 
            API_HASH,
            connection_retries=5,
            retry_delay=1,
            timeout=30,
            request_retries=3
        )
        await client.connect()
        if not await client.is_user_authorized():
            print("Client not authorized, starting authorization...")
            await client.start()
        print("✅ Client connected successfully")
    elif not client.is_connected():
        print("Reconnecting client...")
        await client.connect()
        print("✅ Client reconnected")
    return client


@app.route('/test-message', methods=['POST'])
def test_message():
    """
    Test endpoint to verify API is working
    
    Request body (JSON):
    {
        "recipient": "@username or +phone or user_id"
    }
    """
    async def _test():
        # Validate request
        data = request.get_json()
        
        if not data:
            return {
                'status': 'error',
                'message': 'No JSON data provided'
            }, 400
        
        recipient = data.get('recipient')
        
        if not recipient:
            return {
                'status': 'error',
                'message': 'Missing required field: recipient'
            }, 400
        
        if not API_ID or not API_HASH:
            return {
                'status': 'error',
                'message': 'API credentials not configured'
            }, 500
        
        try:
            # Get client and send test message
            tg_client = await get_client()
            me = await tg_client.get_me()
            
            # Send test message
            test_msg = "🤖 Test message from Telegram API - Connection successful!"
            sent_message = await tg_client.send_message(recipient, test_msg)
            
            return {
                'status': 'success',
                'message': 'Test message sent successfully',
                'api_user': {
                    'id': me.id,
                    'first_name': me.first_name,
                    'username': me.username,
                    'phone': me.phone
                },
                'data': {
                    'message_id': sent_message.id,
                    'recipient': recipient,
                    'date': sent_message.date.isoformat()
                }
            }, 200
        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }, 500
    
    result, status = run_async(_test())
    return jsonify(result), status


@app.route('/send-message', methods=['POST'])
def send_message():
    """
    Send message to a Telegram user/group/channel
    
    Request body (JSON):
    {
        "recipient": "@username or +phone or user_id",
        "message": "Your message text"
    }
    """
    async def _send():
        # Validate request
        data = request.get_json()
        
        if not data:
            return {
                'status': 'error',
                'message': 'No JSON data provided'
            }, 400
        
        recipient = data.get('recipient')
        player_uuid = data.get('player_uuid')
        balance = data.get('balance')
        
        # Use provided message or construct from player_uuid and balance
        message = data.get('message')
        if not message and player_uuid and balance is not None:
            message = f"Ktp {player_uuid} {balance}"
        
        if not recipient or not message:
            return {
                'status': 'error',
                'message': 'Missing required fields: recipient and message'
            }, 400
        
        # Check credentials
        if not API_ID or not API_HASH:
            return {
                'status': 'error',
                'message': 'API credentials not configured'
            }, 500
        
        try:
            # Get client and send message
            tg_client = await get_client()
            sent_message = await tg_client.send_message(recipient, message)
            
            return {
                'status': 'success',
                'message': 'Message sent successfully',
                'data': {
                    'message_id': sent_message.id,
                    'recipient': recipient,
                    'date': sent_message.date.isoformat()
                }
            }, 200
        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }, 500
    
    result, status = run_async(_send())
    return jsonify(result), status


@app.route('/', methods=['GET'])
def home():
    """API home endpoint"""
    return jsonify({
        'name': 'Telegram User Account API',
        'version': '1.0.0',
        'endpoints': {
            'POST /test-message': 'Test API connection (requires JSON: {recipient})',
            'POST /send-message': 'Send message (requires JSON: {recipient, message})'
        }
    }), 200


@app.errorhandler(404)
def not_found(e):
    return jsonify({
        'status': 'error',
        'message': 'Endpoint not found'
    }), 404


@app.errorhandler(500)
def internal_error(e):
    return jsonify({
        'status': 'error',
        'message': 'Internal server error'
    }), 500


if __name__== '__main__':
    print("=" * 60)
    print("Telegram User Account - Flask API")
    print("=" * 60)
    print("\n✅ Starting Flask server...")
    print(f"✅ API ID: {'Configured' if API_ID else 'Not configured'}")
    print(f"✅ API Hash: {'Configured' if API_HASH else 'Not configured'}")
    print("\nEndpoints:")
    print("  POST http://localhost:5000/test-message")
    print("  POST http://localhost:5000/send-message")
    print("=" * 60 + "\n")
    
app.run(debug=True, host='0.0.0.0', port=5000, threaded=True)