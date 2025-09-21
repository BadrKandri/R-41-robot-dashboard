from flask import Flask, render_template, request, jsonify
import serial
import time
import threading
from typing import Optional
import json

app = Flask(__name__)

class BluetoothRobotController:
    def __init__(self, port: str = None, baudrate: int = 9600, auto_connect: bool = False):
        """
        Initialize Bluetooth connection to HC-05 module connected to Arduino
        
        Args:
            port: COM port for HC-05 (e.g., 'COM3', 'COM4')
            baudrate: Communication speed (default 9600)
            auto_connect: Whether to connect immediately (default False for server startup)
        """
        self.port = port
        self.baudrate = baudrate
        self.connection: Optional[serial.Serial] = None
        self.is_connected = False
        self.lock = threading.Lock()
        
        # Command mapping for Arduino (SIMPLIFIED - matching your Arduino code exactly)
        self.command_map = {
            # Movement commands only (F, B, L, R, S)
            "Move forward": "F",
            "Move backward": "B", 
            "Rotate left": "L",
            "Rotate right": "R",
            "Stop motors": "S"
        }
        
        # Only auto-connect if requested
        if auto_connect:
            if not port:
                try:
                    self.auto_detect_port()
                except Exception as e:
                    print(f"⚠️ Auto-detection failed: {e}")
            else:
                try:
                    self.connect()
                except Exception as e:
                    print(f"⚠️ Initial connection failed: {e}")
    
    def auto_detect_port(self):
        """Auto-detect HC-05 on available COM ports"""
        import serial.tools.list_ports
        
        print("🔍 Scanning for HC-05...")
        
        # Get all available COM ports
        ports = serial.tools.list_ports.comports()
        possible_ports = [port.device for port in ports]
        
        # Try to connect to each port
        for port in possible_ports:
            if self.try_connect(port):
                print(f"✅ Connected to HC-05 on {port}")
                return True
                
        print("❌ HC-05 not found. Check pairing and power.")
        return False
    
    def try_connect(self, port: str) -> bool:
        """Try to connect to a specific port"""
        try:
            test_connection = serial.Serial(
                port=port, 
                baudrate=self.baudrate, 
                timeout=2,
                write_timeout=2,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE
            )
            
            time.sleep(1)
            test_connection.write(b'T\n')
            test_connection.flush()
            time.sleep(0.5)
            test_connection.close()
            
            # If we got here, connection works
            self.port = port
            return self.connect()
            
        except Exception:
            return False
    
    def connect(self) -> bool:
        """Connect to HC-05 module"""
        try:
            with self.lock:
                if self.connection and self.connection.is_open:
                    self.connection.close()
                    time.sleep(0.5)
                
                print(f"🔗 Connecting to {self.port}...")
                self.connection = serial.Serial(
                    port=self.port,
                    baudrate=self.baudrate,
                    timeout=2,
                    write_timeout=2,
                    bytesize=serial.EIGHTBITS,
                    parity=serial.PARITY_NONE,
                    stopbits=serial.STOPBITS_ONE
                )
                
                time.sleep(2)
                self.connection.reset_input_buffer()
                self.connection.reset_output_buffer()
                
                self.is_connected = True
                print(f"✅ Connected to HC-05 on {self.port}")
                return True
                
        except Exception as e:
            print(f"❌ Connection failed: {str(e)}")
            self.is_connected = False
            return False
    
    def disconnect(self):
        """Disconnect from HC-05"""
        try:
            with self.lock:
                if self.connection and self.connection.is_open:
                    self.connection.close()
                self.is_connected = False
        except Exception:
            self.is_connected = False
    
    def send_command(self, action: str) -> bool:
        """Send command to Arduino via HC-05"""
        if not self.is_connected:
            return False
        
        command_code = self.command_map.get(action)
        if not command_code:
            return False
        
        return self.send_raw_command(command_code, action)
    
    def send_raw_command(self, command: str, original_action: str = None) -> bool:
        """Send raw command to Arduino"""
        try:
            with self.lock:
                if not self.connection or not self.connection.is_open:
                    return False
                
                command_byte = command.encode('utf-8')
                self.connection.write(command_byte)
                self.connection.flush()
                return True
                
        except Exception:
            self.is_connected = False
            return False
    
    def get_status(self) -> dict:
        """Get connection status"""
        return {
            "connected": self.is_connected,
            "port": self.port,
            "baudrate": self.baudrate
        }
    
    def test_connection(self) -> bool:
        """Test if connection is still alive"""
        if not self.is_connected or not self.connection:
            return False
            
        try:
            # Just check if connection is open, don't send test commands
            # since your Arduino doesn't respond to them
            return self.connection.is_open
        except:
            self.is_connected = False
            return False

# Initialize robot controller
print("🤖 Initializing Robot Controller...")
robot = BluetoothRobotController(port="COM7", auto_connect=False)

# Route to render the web page
@app.route("/")
def index():
    return render_template("index.html")

# Route to handle robot commands
@app.route("/action", methods=["POST"])
def action():
    try:
        action_name = request.form["action"]
        
        # Check if this is a connection test request
        if action_name == "Connect test":
            # Try to connect
            if not robot.is_connected:
                if robot.port:
                    success = robot.connect()
                else:
                    success = robot.auto_detect_port()
                
                return jsonify({
                    "status": "success" if success else "error",
                    "message": "Connected successfully" if success else "Connection failed",
                    "connected": robot.is_connected
                })
            else:
                return jsonify({
                    "status": "success",
                    "message": "Already connected",
                    "connected": True
                })
        
        # For regular commands, check if connected first
        if not robot.is_connected:
            return jsonify({
                "status": "error",
                "message": "Not connected - please connect first",
                "connected": False
            }), 400
        
        # Send command via Bluetooth
        if robot.is_connected:
            success = robot.send_command(action_name)
            
            if success:
                return jsonify({
                    "status": "success",
                    "message": f"Command sent",
                    "connected": robot.is_connected
                })
            else:
                return jsonify({
                    "status": "error", 
                    "message": "Send failed",
                    "connected": robot.is_connected
                }), 500
        else:
            return jsonify({
                "status": "error",
                "message": "Not connected",
                "connected": False
            }), 500
            
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Error: {str(e)}",
            "connected": False
        }), 500

# Route to get robot status
@app.route("/status", methods=["GET"])
def status():
    return jsonify(robot.get_status())

# Route to connect to Bluetooth
@app.route("/connect", methods=["POST"])
def connect():
    try:
        if robot.is_connected:
            return jsonify({
                "status": "success",
                "message": "Already connected",
                "connected": True
            })
        
        # Try to connect
        if robot.port:
            success = robot.connect()
        else:
            success = robot.auto_detect_port()
        
        return jsonify({
            "status": "success" if success else "error",
            "message": "Connected successfully" if success else "Connection failed",
            "connected": robot.is_connected
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Connection error: {str(e)}",
            "connected": False
        }), 500

# Route to test connection
@app.route("/test", methods=["POST"])
def test():
    try:
        success = robot.test_connection()
        return jsonify({
            "status": "success" if success else "error",
            "message": "Connection test successful" if success else "Connection test failed",
            "connected": robot.is_connected
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Test error: {str(e)}",
            "connected": False
        }), 500

# Route to reconnect Bluetooth
@app.route("/reconnect", methods=["POST"])
def reconnect():
    try:
        robot.disconnect()
        time.sleep(1)
        success = robot.auto_detect_port() if not robot.port else robot.connect()
        
        return jsonify({
            "status": "success" if success else "error",
            "message": "Reconnected successfully" if success else "Reconnection failed",
            "connected": robot.is_connected
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Reconnection error: {str(e)}",
            "connected": False
        }), 500

# Cleanup on app shutdown
def cleanup():
    robot.disconnect()

if __name__ == "__main__":
    try:
        print("🌐 Server running on http://localhost:5000")
        app.run(debug=True, use_reloader=False)
    except KeyboardInterrupt:
        print("\n🛑 Shutting down...")
        cleanup()
    except Exception as e:
        print(f"❌ Server error: {str(e)}")
        cleanup()
