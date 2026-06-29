import pyvista as pv
import pyviewfactor as pvf


def calculate_diag_viewfactor(L, D):
    # L is the side length (also height), D is the gap (Gap)
    center_c = [0.0, 0.0, 0.0]
    center_ne = [L + D, L + D, 0.0]  # Center coordinates of northeast neighbor

    # --- 1. Define the face of the central satellite (C) ---
    # North face (N): located at y = L/2, normal should point to +y
    face_c_n = pv.Rectangle(
        [
            [L / 2, L / 2, -L / 2],  # Point A (bottom right)
            [-L / 2, L / 2, -L / 2],  # Point B (bottom left, vector AB is -x)
            [L / 2, L / 2, L / 2],  # Point C (top right, vector AC is +z)
        ]
    )  # (-x) X (+z) = +y direction

    # East face (E): located at x = L/2, normal should point to +x
    face_c_e = pv.Rectangle(
        [
            [L / 2, -L / 2, -L / 2],  # Point A
            [L / 2, L / 2, -L / 2],  # Point B (vector AB is +y)
            [L / 2, -L / 2, L / 2],  # Point C (vector AC is +z)
        ]
    )  # (+y) X (+z) = +x direction

    # --- 2. Define the faces of the northeast neighbor (NE) ---
    # South face (S): located at y = L/2 + D, normal should point to -y
    face_ne_s = pv.Rectangle(
        [
            [center_ne[0] - L / 2, L / 2 + D, -L / 2],  # Point A
            [center_ne[0] + L / 2, L / 2 + D, -L / 2],  # Point B (+x)
            [center_ne[0] - L / 2, L / 2 + D, L / 2],  # Point C (+z)
        ]
    )  # (+x) X (+z) = -y direction

    # West face (W): located at x = L/2 + D, normal should point to -x
    face_ne_w = pv.Rectangle(
        [
            [L / 2 + D, center_ne[1] + L / 2, -L / 2],  # Point A
            [L / 2 + D, center_ne[1] - L / 2, -L / 2],  # Point B (-y)
            [L / 2 + D, center_ne[1] + L / 2, L / 2],  # Point C (+z)
        ]
    )  # (-y) X (+z) = -x direction

    # --- 3. Calculate paired View Factors ---
    pairs = [
        (face_c_n, face_ne_s),  # Parallel offset 1
        (face_c_e, face_ne_w),  # Parallel offset 2
        (face_c_n, face_ne_w),  # Perpendicular pair 1
        (face_c_e, face_ne_s),  # Perpendicular pair 2
    ]

    total_f = 0
    results = []
    for m1, m2 in pairs:
        if pvf.get_visibility(m1, m2)[0]:
            f = pvf.compute_viewfactor(m1, m2)
            total_f += f
            results.append(f)
        else:
            results.append(0.0)

    return total_f


def calculate_facing_viewfactor(L, D):
    """
    Calculate the face-to-face view factor between facing neighbors (e.g., due north, due east)
    L: Satellite side length (H=L), D: Gap distance
    """
    # --- 1. Define the north face of the central satellite (C_North) ---
    # Located at y = L/2, normal pointing to +y
    # Vertex order A->B->C determines the normal direction (AB x AC)
    face_c_n = pv.Rectangle(
        [
            [L / 2, L / 2, -L / 2],  # A
            [-L / 2, L / 2, -L / 2],  # B (vector AB is -x)
            [L / 2, L / 2, L / 2],  # C (vector AC is +z)
        ]
    )  # (-x) x (+z) = +y

    # --- 2. Define the south face of the due north neighbor (Neighbor_South) ---
    # Located at y = L/2 + D, normal pointing to -y
    # Its Y coordinate equals the central satellite face Y coordinate + gap D
    face_n_s = pv.Rectangle(
        [
            [-L / 2, L / 2 + D, -L / 2],  # A
            [L / 2, L / 2 + D, -L / 2],  # B (vector AB is +x)
            [-L / 2, L / 2 + D, L / 2],  # C (vector AC is +z)
        ]
    )  # (+x) x (+z) = -y

    # --- 3. Calculate View Factor ---
    # As long as D > 0 and normals are opposite, visibility is theoretically always True
    if pvf.get_visibility(face_c_n, face_n_s)[0]:
        f_val = pvf.compute_viewfactor(face_c_n, face_n_s)
        return f_val
    else:
        return 0.0


if __name__ == "__main__":
    # Example usage:
    f_side = calculate_facing_viewfactor(L=3, D=3)
    print(f"Facing Neighbor View Factor (Face-to-Face): {f_side:.6f}")

    f_diag = calculate_diag_viewfactor(L=3, D=3)
    print(f"Calculated Diagonal View Factor: {f_diag:.6f}")
