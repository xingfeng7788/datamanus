import pytest
import os
from src.tools.visualization import create_plot_tool, ASSETS_DIR

class TestVisualizationTool:
    @pytest.fixture(autouse=True)
    def setup_teardown(self):
        # Setup: Ensure assets directory exists
        os.makedirs(ASSETS_DIR, exist_ok=True)
        yield
        # Teardown: Clean up created files? 
        # For now, we might want to keep them to inspect, or delete specific test files.
        # Let's delete the test file.
        test_file = os.path.join(ASSETS_DIR, "test_plot.png")
        if os.path.exists(test_file):
            os.remove(test_file)

    def test_create_plot(self):
        data = "x,y\n1,10\n2,20\n3,30"
        result = create_plot_tool.invoke({
            "data_csv": data,
            "x_col": "x",
            "y_col": "y",
            "plot_type": "line",
            "title": "Test Plot",
            "filename": "test_plot.png"
        })
        
        assert "Plot saved successfully" in result
        assert os.path.exists(os.path.join(ASSETS_DIR, "test_plot.png"))

    def test_create_plot_invalid_type(self):
        data = "x,y\n1,10\n2,20"
        result = create_plot_tool.invoke({
            "data_csv": data,
            "x_col": "x",
            "y_col": "y",
            "plot_type": "invalid_type",
            "title": "Test Plot",
            "filename": "test_plot_fail.png"
        })
        
        assert "Error: Unsupported plot type" in result
