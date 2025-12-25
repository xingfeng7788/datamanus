import logging
import matplotlib.pyplot as plt
import pandas as pd
import io
import os
import platform
from typing import Annotated
from langchain_core.tools import tool
from .decorators import log_io

logger = logging.getLogger(__name__)

ASSETS_DIR = "assets"

def configure_fonts():
    """Configure matplotlib fonts to support Chinese."""
    system_name = platform.system()
    if system_name == "Darwin":  # macOS
        plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'PingFang SC', 'Heiti TC', 'sans-serif']
    elif system_name == "Windows":
        plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'sans-serif']
    else:  # Linux / Docker
        plt.rcParams['font.sans-serif'] = ['WenQuanYi Micro Hei', 'SimHei', 'DejaVu Sans', 'sans-serif']
    
    plt.rcParams['axes.unicode_minus'] = False

@tool
@log_io
def create_plot_tool(
    data_csv: Annotated[str, "The data in CSV format string."],
    x_col: Annotated[str, "The name of the column to use for the X axis."],
    y_col: Annotated[str, "The name of the column to use for the Y axis."],
    plot_type: Annotated[str, "The type of plot to create (line, bar, scatter)."],
    title: Annotated[str, "The title of the plot."],
    filename: Annotated[str, "The filename to save the plot as (e.g., 'plot.png')."]
):
    """Create a plot from CSV data and save it to the assets directory. 
    Supported plot types: 'line', 'bar', 'scatter'."""
    try:
        configure_fonts()
        
        # Parse CSV data
        df = pd.read_csv(io.StringIO(data_csv))
        
        plt.figure(figsize=(10, 6))
        
        if plot_type == 'line':
            plt.plot(df[x_col], df[y_col])
        elif plot_type == 'bar':
            plt.bar(df[x_col], df[y_col])
        elif plot_type == 'scatter':
            plt.scatter(df[x_col], df[y_col])
        else:
            return f"Error: Unsupported plot type '{plot_type}'"
            
        plt.title(title)
        plt.xlabel(x_col)
        plt.ylabel(y_col)
        plt.grid(True)
        
        # Ensure assets directory exists
        os.makedirs(ASSETS_DIR, exist_ok=True)
        filepath = os.path.join(ASSETS_DIR, filename)
        
        plt.savefig(filepath)
        plt.close()
        
        return f"Plot saved successfully to {filepath}"
    except Exception as e:
        logger.error(f"Visualization failed: {e}")
        return f"Error creating plot: {e}"
