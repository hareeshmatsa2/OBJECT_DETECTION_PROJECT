import sys
import os
from PySide6.QtWidgets import QApplication
from ui.dashboard import DashboardWindow

def main():
    """
    Main entry point for the Weather-Adaptive Enhanced CWAD-YOLO Desktop Application.
    """
    # Enforce absolute python search path to prevent import error variations
    project_root = os.path.dirname(os.path.abspath(__file__))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
        
    app = QApplication(sys.argv)
    app.setStyle("Fusion") # Dark Mode looks best on Fusion style base
    
    window = DashboardWindow()
    window.show()
    
    sys.exit(app.exec())

if __name__ == '__main__':
    main()
