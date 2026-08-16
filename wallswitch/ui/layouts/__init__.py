from .carousel import CarouselLayout
from .grid import GridLayout
from .coverflow import CoverFlowLayout
from .sidebar import SidebarLayout

def get_layout(name: str, items: list):
    layouts = {
        "carousel": CarouselLayout,
        "grid": GridLayout,
        "coverflow": CoverFlowLayout,
        "sidebar": SidebarLayout
    }
    cls = layouts.get(name.lower(), CarouselLayout)
    return cls(items)
