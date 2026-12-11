"""
analysis.py
===========
Security & quality analysis of the biometric palm-key encryption.

Metrics computed
----------------
  1. Entropy         (per channel — plain, encrypted, decrypted)
  2. NPCR & UACI     (sensitivity to 1-pixel change in plain image)
  3. MSE & PSNR      (plain vs decrypted — measures losslessness)
  4. Histogram plots (plain / encrypted / decrypted)
  5. Entropy bar chart (plain vs encrypted vs decrypted, per channel)

Prerequisites
-------------
  Run encrypt.py first so that encrypted.png, decrypted.png, and keys.npy exist.
  For NPCR/UACI we also generate encrypted_modified.png here automatically.

Usage:
    python analysis.py
"""

import cv2
import numpy as np
import matplotlib
matplotlib.use('Agg')          # headless – safe for all environments
import matplotlib.pyplot as plt
from math import log2, log10
import os

from crypto_core import load_resize, encrypt

os.makedirs("results/analysis", exist_ok=True)

# ─────────────────────────────────────────────────────────
# Load images
# ─────────────────────────────────────────────────────────
plain     = cv2.imread("barbara.png")
enc_orig  = cv2.imread("encrypted.png")
dec_img   = cv2.imread("decrypted.png")

if plain is None:
    raise FileNotFoundError("barbara.png not found. Place it in the working directory.")
if enc_orig is None:
    raise FileNotFoundError("encrypted.png not found. Run encrypt.py first.")

palm_path = input("Enter palm image path (same key used for encryption): ").strip()
key_img   = load_resize(palm_path)

# ── Generate encrypted_modified.png (1-pixel change → avalanche) ─────────────
plain_mod          = load_resize("barbara.png").copy()
plain_mod[0, 0, 0] = (int(plain_mod[0, 0, 0]) + 1) % 256   # flip one pixel
enc_mod, _         = encrypt(plain_mod, key_img)
cv2.imwrite("encrypted_modified.png", enc_mod)
cv2.imwrite("results/analysis/encrypted_modified.png", enc_mod)

# Re-read as BGR arrays of the same size
plain    = load_resize("barbara.png")
enc_orig = load_resize("encrypted.png")

pB,  pG,  pR  = cv2.split(plain)
e1B, e1G, e1R = cv2.split(enc_orig)
e2B, e2G, e2R = cv2.split(enc_mod)

# ─────────────────────────────────────────────────────────
# Utility helpers
# ─────────────────────────────────────────────────────────

def entropy(channel: np.ndarray) -> float:
    """Shannon entropy (bits) of an 8-bit image channel."""
    hist = np.histogram(channel.flatten(), bins=256, range=(0, 256))[0]
    prob = hist / hist.sum()
    return -sum(p * log2(p) for p in prob if p > 0)


def mse_ch(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.mean((a.astype(np.float64) - b.astype(np.float64)) ** 2))


def psnr_val(m: float) -> float:
    return float('inf') if m == 0 else 10 * log10(255 ** 2 / m)


def npcr(c1: np.ndarray, c2: np.ndarray) -> float:
    return np.sum(c1 != c2) / c1.size * 100


def uaci(c1: np.ndarray, c2: np.ndarray) -> float:
    return np.sum(np.abs(c1.astype(np.int16) - c2.astype(np.int16))) / (255 * c1.size) * 100


# ─────────────────────────────────────────────────────────
# 1. Information Entropy Analysis
#    Plain, Encrypted, and Decrypted — Baboon image, R/G/B
# ─────────────────────────────────────────────────────────

print("\n" + "=" * 60)
print("  INFORMATION ENTROPY ANALYSIS — BABOON IMAGE")
print("  (Shannon entropy in bits per channel, max = 8.0)")
print("=" * 60)

# Compute entropy for plain and encrypted unconditionally
ent_plain = {
    'R': entropy(pR),
    'G': entropy(pG),
    'B': entropy(pB),
}
ent_enc = {
    'R': entropy(e1R),
    'G': entropy(e1G),
    'B': entropy(e1B),
}

# Compute entropy for decrypted image if available
ent_dec = None
if dec_img is not None:
    dec_resized = cv2.resize(dec_img, (plain.shape[1], plain.shape[0]))
    dB, dG, dR  = cv2.split(dec_resized)
    ent_dec = {
        'R': entropy(dR),
        'G': entropy(dG),
        'B': entropy(dB),
    }

# ── Console table ────────────────────────────────────────
col_w = 14
header_cols = ["Image\\Channel", "R (bits)", "G (bits)", "B (bits)", "Mean (bits)"]
print(f"\n{'Image':<{col_w}} {'R':>{col_w}} {'G':>{col_w}} {'B':>{col_w}} {'Mean':>{col_w}}")
print("-" * (col_w * 5))

for label, ent in [("Plain",     ent_plain),
                   ("Encrypted", ent_enc),
                   ("Decrypted", ent_dec if ent_dec else {})]:
    if not ent:
        print(f"{label:<{col_w}} {'N/A (run decrypt.py)':>{col_w * 4}}")
        continue
    mean_e = sum(ent.values()) / 3
    print(
        f"{label:<{col_w}}"
        f" {ent['R']:>{col_w}.6f}"
        f" {ent['G']:>{col_w}.6f}"
        f" {ent['B']:>{col_w}.6f}"
        f" {mean_e:>{col_w}.6f}"
    )

print("-" * (col_w * 5))
print(f"{'Ideal (enc)':<{col_w}} {'8.000000':>{col_w}} {'8.000000':>{col_w}} {'8.000000':>{col_w}} {'8.000000':>{col_w}}")

print("\n  Notes:")
print("  • Plain image entropy is typically 6–8 bits (natural pixel correlations).")
print("  • Ideal encrypted image entropy ≈ 8.0 bits (uniform distribution).")
print("  • Decrypted entropy should closely match the plain image (lossless).")

# ── Entropy deviation from ideal ─────────────────────────
print(f"\n{'':─<60}")
print("  Entropy deviation from ideal (8.0 bits):")
print(f"{'':─<60}")
for label, ent in [("Plain",     ent_plain),
                   ("Encrypted", ent_enc),
                   ("Decrypted", ent_dec if ent_dec else {})]:
    if not ent:
        continue
    devs = {ch: abs(8.0 - v) for ch, v in ent.items()}
    mean_dev = sum(devs.values()) / 3
    print(
        f"  {label:<12}  "
        f"R: {devs['R']:.6f}   G: {devs['G']:.6f}   B: {devs['B']:.6f}   "
        f"Mean Δ: {mean_dev:.6f}"
    )

# ── Visual quality assessment ─────────────────────────────
print(f"\n{'':─<60}")
print("  Encryption quality (based on entropy):")
for ch in ('R', 'G', 'B'):
    e_val = ent_enc[ch]
    delta = abs(8.0 - e_val)
    rating = "✅ Excellent" if delta < 0.01 else ("⚠️  Acceptable" if delta < 0.1 else "❌ Poor")
    print(f"  Channel {ch}: {e_val:.6f} bits  (Δ={delta:.6f})  → {rating}")

# ── Entropy bar chart ─────────────────────────────────────
channels = ['R', 'G', 'B']
labels   = ['Plain', 'Encrypted']
colors   = {'Plain': '#4C72B0', 'Encrypted': '#DD8452', 'Decrypted': '#55A868'}
x        = np.arange(len(channels))
bar_w    = 0.25

fig, ax = plt.subplots(figsize=(9, 5))
fig.patch.set_facecolor('#F7F7F7')
ax.set_facecolor('#F7F7F7')

# Determine how many groups to plot
groups = [("Plain", ent_plain), ("Encrypted", ent_enc)]
if ent_dec:
    groups.append(("Decrypted", ent_dec))

n_groups  = len(groups)
offsets   = np.linspace(-(n_groups - 1) / 2, (n_groups - 1) / 2, n_groups) * bar_w

for i, (label, ent) in enumerate(groups):
    vals = [ent[ch] for ch in channels]
    bars = ax.bar(x + offsets[i], vals, bar_w * 0.9,
                  label=label, color=colors[label], zorder=3,
                  edgecolor='white', linewidth=0.6)
    for bar, v in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 0.012,
                f"{v:.4f}", ha='center', va='bottom', fontsize=7.5,
                color='#333333', fontweight='bold')

# Ideal entropy reference line
ax.axhline(8.0, color='crimson', linewidth=1.4, linestyle='--',
           label='Ideal entropy (8.0)', zorder=4)

ax.set_xticks(x)
ax.set_xticklabels(['Channel R', 'Channel G', 'Channel B'], fontsize=11)
ax.set_ylim(0, 8.4)
ax.set_ylabel("Entropy (bits)", fontsize=11)
ax.set_title(
    "Information Entropy Analysis — Baboon Image\n"
    "Plain vs Encrypted vs Decrypted (R, G, B Channels)",
    fontsize=12, fontweight='bold', pad=12
)
ax.yaxis.grid(True, linestyle='--', alpha=0.5, zorder=0)
ax.set_axisbelow(True)
ax.legend(fontsize=9, loc='lower right', framealpha=0.9)

plt.tight_layout()
entropy_out = "results/analysis/entropy_analysis.png"
plt.savefig(entropy_out, dpi=150, bbox_inches='tight')
print(f"\n✅ Entropy bar chart saved: {entropy_out}")
plt.close()


# ─────────────────────────────────────────────────────────
# 2. NPCR & UACI
# ─────────────────────────────────────────────────────────

print("\n" + "=" * 60)
print("  NPCR & UACI — 1-pixel change sensitivity")
print("=" * 60)
print(f"\n{'Channel':>8} {'NPCR (%)':>12} {'UACI (%)':>12}   "
      "(ideal: NPCR ≈ 99.6%, UACI ≈ 33.5%)")
print("-" * 50)
for ch, c1, c2 in [('R', e1R, e2R), ('G', e1G, e2G), ('B', e1B, e2B)]:
    print(f"{ch:>8} {npcr(c1, c2):>12.4f} {uaci(c1, c2):>12.4f}")


# ─────────────────────────────────────────────────────────
# 3. MSE & PSNR (plain vs decrypted)
# ─────────────────────────────────────────────────────────

print("\n" + "=" * 60)
print("  MSE & PSNR — Plain vs Decrypted")
print("=" * 60)

if dec_img is None:
    print("\n  decrypted.png not found — skipping (run decrypt.py first).")
else:
    mR  = mse_ch(pR, dR);  mG = mse_ch(pG, dG);  mB = mse_ch(pB, dB)
    mOv = mse_ch(plain, dec_resized)

    print(f"\n{'Channel':>8} {'MSE':>18} {'PSNR (dB)':>14}")
    print("-" * 44)
    for ch, m in [('R', mR), ('G', mG), ('B', mB)]:
        pv = psnr_val(m)
        pv_str = '∞ (perfect)' if pv == float('inf') else f'{pv:>14.4f}'
        print(f"{ch:>8} {m:>18.6f} {pv_str}")
    print("-" * 44)
    pv_ov = psnr_val(mOv)
    pv_str = '∞ (perfect)' if pv_ov == float('inf') else f'{pv_ov:>14.4f}'
    print(f"{'Overall':>8} {mOv:>18.6f} {pv_str}")

    print("\n  Interpretation:")
    print("  MSE = 0   → perfect lossless reconstruction")
    print("  PSNR > 30 → good quality despite any attack")
    if pv_ov == float('inf'):
        print("\n  ✅ PERFECT — decryption is 100% lossless.")
    elif pv_ov >= 30:
        print(f"\n  ✅ GOOD   — PSNR = {pv_ov:.2f} dB")
    else:
        print(f"\n  ⚠️  DEGRADED — PSNR = {pv_ov:.2f} dB")


# ─────────────────────────────────────────────────────────
# 4. Histogram plots
# ─────────────────────────────────────────────────────────

def plot_hist(ax, channel, title, color):
    hist = cv2.calcHist([channel], [0], None, [256], [0, 256])
    ax.plot(hist, color=color)
    ax.set_title(title, fontsize=9)
    ax.set_xlim([0, 256])
    ax.set_yticks([])


rows = 3 if dec_img is not None else 2
fig, axes = plt.subplots(rows, 3, figsize=(12, rows * 3))
fig.suptitle(
    "Histogram Analysis — Biometric Palm Key Encryption (Baboon)",
    fontsize=13, fontweight='bold'
)

for col, (ch, pc, ec, color) in enumerate(
        [('R', pR, e1R, 'red'), ('G', pG, e1G, 'green'), ('B', pB, e1B, 'blue')]):
    plot_hist(axes[0][col], pc, f"Plain {ch}",     color)
    plot_hist(axes[1][col], ec, f"Encrypted {ch}", color)
    if rows == 3:
        dc = [dR, dG, dB][col]
        plot_hist(axes[2][col], dc, f"Decrypted {ch}", color)

axes[0][0].set_ylabel("Plain",     fontsize=10, fontweight='bold')
axes[1][0].set_ylabel("Encrypted", fontsize=10, fontweight='bold')
if rows == 3:
    axes[2][0].set_ylabel("Decrypted", fontsize=10, fontweight='bold')

plt.tight_layout()
hist_out = "results/analysis/histogram_analysis.png"
plt.savefig(hist_out, dpi=150, bbox_inches='tight')
print(f"\n✅ Histogram saved: {hist_out}")
plt.close()

print("\n" + "=" * 60)
print("  ANALYSIS COMPLETED")
print("=" * 60)