import streamlit as st
import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from itertools import permutations
import random

# ==========================
# Logika pakowania (z Tkinter → bez zmian w algorytmie)
# ==========================
class Product:
    def __init__(self, width, height, depth, name=""):
        self.original_dims = (width, height, depth)
        self.name = name

    def get_orientations(self):
        return set(permutations(self.original_dims))

class PackedProduct:
    def __init__(self, position, dimensions, name):
        self.position = position
        self.dimensions = dimensions
        self.name = name


def is_collision(pos, dims, placed):
    x1, y1, z1 = pos
    w1, d1, h1 = dims
    for p in placed:
        x2, y2, z2 = p.position
        w2, d2, h2 = p.dimensions
        if (x1 < x2 + w2 and x1 + w1 > x2 and
            y1 < y2 + d2 and y1 + d1 > y2 and
            z1 < z2 + h2 and z1 + h1 > z2):
            return True
    return False


def find_blb_position(product, placed, box_limit):
    best_pos = None
    best_volume = None
    for dims in product.get_orientations():
        w, h, d = dims
        candidate_positions = [(0, 0, 0)]
        for p in placed:
            px, py, pz = p.position
            pw, pd, ph = p.dimensions
            candidate_positions.extend([
                (px + pw, py, pz),
                (px, py + pd, pz),
                (px, py, pz + ph),
            ])
        for pos in candidate_positions:
            x, y, z = pos
            if x + w <= box_limit[0] and y + d <= box_limit[1] and z + h <= box_limit[2]:
                if not is_collision(pos, (w, d, h), placed):
                    vol = max(x + w, box_limit[0]) * max(y + d, box_limit[1]) * max(z + h, box_limit[2])
                    if best_volume is None or vol < best_volume:
                        best_volume = vol
                        best_pos = (pos, (w, d, h))
    if best_pos:
        return best_pos
    return None, None


def pack_products(products, box_limit):
    n = len(products)
    if n <= 7:
        perms = list(permutations(products))
    else:
        perms = [random.sample(products, n) for _ in range(1000)]

    best_layout = None
    best_box = None

    for order in perms:
        placed = []
        max_x = max_y = max_z = 0
        fits = True
        for p in order:
            pos, dims = find_blb_position(p, placed, box_limit)
            if pos is None:
                fits = False
                break
            placed.append(PackedProduct(pos, dims, p.name))
            max_x = max(max_x, pos[0] + dims[0])
            max_y = max(max_y, pos[1] + dims[1])
            max_z = max(max_z, pos[2] + dims[2])
        if fits:
            final_box = (max_x, max_y, max_z)
            if best_box is None or (final_box[0] * final_box[1] * final_box[2] < best_box[0] * best_box[1] * best_box[2]):
                best_box = final_box
                best_layout = placed

    return best_box, best_layout


def draw_cuboid(ax, pos, size, color, label):
    x, y, z = pos
    dx, dy, dz = size
    vertices = np.array([
        [x, y, z],
        [x + dx, y, z],
        [x + dx, y + dy, z],
        [x, y + dy, z],
        [x, y, z + dz],
        [x + dx, y, z + dz],
        [x + dx, y + dy, z + dz],
        [x, y + dy, z + dz],
    ])
    faces = [
        [vertices[j] for j in [0, 1, 2, 3]],
        [vertices[j] for j in [4, 5, 6, 7]],
        [vertices[j] for j in [0, 1, 5, 4]],
        [vertices[j] for j in [2, 3, 7, 6]],
        [vertices[j] for j in [1, 2, 6, 5]],
        [vertices[j] for j in [4, 7, 3, 0]],
    ]
    rgba_color = list(color[:3]) + [0.5]
    ax.add_collection3d(Poly3DCollection(faces, facecolors=[rgba_color], edgecolors='k', linewidths=1))
    cx, cy, cz = x + dx / 2, y + dy / 2, z + dz / 2
    ax.text(cx, cy, cz, label, color='white', ha='center', va='center', fontsize=10, fontweight='bold')

# ==========================
# Interfejs Streamlit (web)
# ==========================
st.set_page_config(page_title="Pakowanie produktów 3D – wersja web", layout="wide")
st.title("Pakowanie produktów 3D – wersja web")

if "products" not in st.session_state:
    st.session_state.products = []
    st.session_state.counter = 0

with st.sidebar:
    st.header("Dodaj produkt")
    col1, col2, col3 = st.columns(3)
    with col1:
        w = st.number_input("Szerokość", min_value=0.0, value=10.0, step=1.0, format="%.2f")
    with col2:
        h = st.number_input("Wysokość", min_value=0.0, value=10.0, step=1.0, format="%.2f")
    with col3:
        d = st.number_input("Głębokość", min_value=0.0, value=10.0, step=1.0, format="%.2f")
    if st.button("Dodaj produkt"):
        st.session_state.counter += 1
        name = f"P{st.session_state.counter}"
        st.session_state.products.append(Product(w, h, d, name))

    st.divider()
    st.subheader("Lista produktów")
    if st.session_state.products:
        items = [f"{p.name}: {p.original_dims[0]} x {p.original_dims[1]} x {p.original_dims[2]}" for p in st.session_state.products]
        remove_idx = st.selectbox("Usuń wybrany", options=list(range(len(items))), format_func=lambda i: items[i])
        if st.button("Usuń zaznaczony"):
            st.session_state.products.pop(remove_idx)
    else:
        st.caption("Brak produktów.")

    st.divider()
    st.subheader("Maks. wymiary pudełka")
    bx = st.number_input("X [cm]", min_value=0.0, value=50.0, step=1.0, format="%.2f")
    by = st.number_input("Y [cm]", min_value=0.0, value=50.0, step=1.0, format="%.2f")
    bz = st.number_input("Z [cm]", min_value=0.0, value=50.0, step=1.0, format="%.2f")
    run = st.button("Pakuj produkty")

col_plot, col_info = st.columns([3, 1])

if run:
    if not st.session_state.products:
        st.warning("Brak produktów!")
    else:
        box_limit = (bx, by, bz)
        box_size, layout = pack_products(st.session_state.products, box_limit)
        if layout is None:
            st.error("Nie udało się zmieścić produktów w zadanym pudełku!")
        else:
            with col_plot:
                fig = plt.figure(figsize=(8, 6))
                ax = fig.add_subplot(111, projection='3d')
                colors = plt.cm.get_cmap("hsv", len(layout))
                for idx, p in enumerate(layout):
                    draw_cuboid(ax, p.position, p.dimensions, colors(idx), p.name)
                ax.set_xlim([0, box_size[0]])
                ax.set_ylim([0, box_size[1]])
                ax.set_zlim([0, box_size[2]])
                ax.set_xlabel("X [cm]")
                ax.set_ylabel("Y [cm]")
                ax.set_zlabel("Z [cm]")
                st.pyplot(fig, clear_figure=True)

            with col_info:
                V_box = box_size[0] * box_size[1] * box_size[2]
                V_products = sum(p.dimensions[0] * p.dimensions[1] * p.dimensions[2] for p in layout)
                filled_percent = (V_products / V_box) * 100 if V_box else 0
                empty_percent = 100 - filled_percent

                st.subheader("Podsumowanie")
                st.markdown(
                    f"""
                    **Pudełko:** {box_size[0]:.2f} × {box_size[1]:.2f} × {box_size[2]:.2f} cm  
                    **Objętość pudełka:** {V_box:.2f} cm³  
                    **Objętość produktów:** {V_products:.2f} cm³  
                    **Zajętość:** {filled_percent:.2f}%  
                    **Pusta przestrzeń:** {empty_percent:.2f}%
                    """
                )
else:
    st.info("Dodaj produkty, ustaw limit pudełka i kliknij **Pakuj produkty** w panelu bocznym.")
