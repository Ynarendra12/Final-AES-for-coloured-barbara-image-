# Biometric Palm-Key Image Encryption — Full Pipeline

# Barbara Color Image Encryption and Analysis

This project encrypts the color image `barbara.png` using a palm image as a key. It includes scripts for decryption, image-quality measurements, and several statistical and attack analyses.

> **Research/demo project:** This is a custom image-encryption scheme, not a standardized or independently audited encryption system. It does not provide authenticated encryption or tamper detection. Do not rely on it to protect sensitive data in production.

## Project files

- `crypto_core.py` — shared encryption, decryption, key derivation, and image helpers.
- `encrypt.py` — encrypts `barbara.png`.
- `decrypt.py` — decrypts an encrypted image.
- `check_image.py` — reports image dimensions, channels, and basic statistics.
- `error_check_mse.py` — compares `barbara.png` with `decrypted.png` using MSE and PSNR.
- `analysis.py` — calculates entropy, NPCR/UACI, MSE/PSNR, and creates plots.
- `correlation_analysis.py` — measures adjacent-pixel correlation and creates channel plots.
- `nist_test.py` — runs 16 NIST SP 800-22-style statistical tests on a generated bit sequence.
- `noise_attacks.py` — simulates Gaussian and salt-and-pepper noise.
- `occlusion_attack.py` — generates occlusion examples and reports MSE/PSNR.
- `plot_results.py` — creates a plot from previously generated occlusion images.
- `plot_sp_noise.py` — re-saves previously generated noise-analysis figures.
- `results/` — generated images and analysis figures.

## Requirements

Use Python and install the project dependencies:

```bash
python -m pip install numpy opencv-python pycryptodome scipy matplotlib
```

Run the commands from the project directory, where `barbara.png` and the Python scripts are located. The encryption and analysis scripts resize images to 256 × 256 internally.

You also need a palm image on your computer. Enter its path when prompted. The palm image is sensitive biometric data: do not publish it. `Palm.png` and `keys.npy` are ignored by Git, but other palm-image filenames should also be kept out of the repository.

## Quick start

### 1. Check the source image

```bash
python check_image.py barbara.png
```

### 2. Encrypt

```bash
python encrypt.py
```

When prompted, enter the path to your palm image, for example:

```text
Palm.png
```

The script saves:

- `encrypted.png`
- `results/encrypted/encrypted.png`
- `keys.npy` — locally saved decryption keys; keep this private and do not publish it.

It also prints the encryption operation’s elapsed time in seconds. The measurement covers the encryption function, not image loading or saving.

### 3. Decrypt

```bash
python decrypt.py
```

Enter the encrypted-image path, or press Enter to use `encrypted.png`. Then enter the path to the **same palm image** used for encryption.

The script saves:

- `decrypted.png`
- `results/decrypted/decrypted.png`

It also prints the decryption operation’s elapsed time in seconds. If `keys.npy` is present, the script loads it. If it is absent, the script attempts to derive the keys using the palm image and `barbara.png`.

### 4. Check reconstruction quality

```bash
python error_check_mse.py
```

For a successful, unmodified encrypt/decrypt cycle, the expected result is MSE of 0 and infinite PSNR.

## Analysis scripts

Run these from the project directory. Scripts that need the palm key will prompt for its path.

### Entropy, NPCR/UACI, histograms, MSE/PSNR

```bash
python analysis.py
```

Requires `barbara.png` and `encrypted.png`; `decrypted.png` is used for the decryption comparison when available. The script asks for the palm image to generate a second encryption after changing one pixel.

Creates files under `results/analysis/`, including:

- `encrypted_modified.png`
- `entropy_analysis.png`
- `histogram_analysis.png`

### Pixel correlation

```bash
python correlation_analysis.py
```

Prints horizontal, vertical, and diagonal correlation measurements and creates per-channel figures under `results/correlation/`.

### NIST-style statistical tests

```bash
python nist_test.py
```

Generates a 1,000,000-bit sequence and prints p-values and pass/fail results for 16 implemented statistical tests. These results are not an official NIST certification and do not establish that the encryption scheme is secure.

### Noise analysis

```bash
python noise_attacks.py
```

Creates:

- `results/noise/gaussian_noise_results.png`
- `results/noise/sp_noise_results.png`

### Occlusion analysis

```bash
python occlusion_attack.py
```

Creates occlusion example images under `results/occlusion_encrypted/` and `results/occlusion_decrypted/`, plus:

- `results/occlusion_results.png`

### Optional figure scripts

```bash
python plot_results.py
python plot_sp_noise.py
```

Run `plot_results.py` after `occlusion_attack.py`. Run `plot_sp_noise.py` after `noise_attacks.py`. Some output labels and fallback paths in these plotting scripts still use the old Baboon name.

## High-level algorithm

1. Images are resized to 256 × 256.
2. The palm image is hashed to derive channel-specific key material.
3. AES-CTR-generated values are used to create 16 × 16 block permutations.
4. The image channels are permuted, XOR-mixed, combined across channels, and diffused with a pseudorandom layer.
5. The inverse operations reconstruct the image during decryption.

Keep the palm image and `keys.npy` private. Do not commit biometric images or key files, even if they use different filenames.
- The palm image **must** be identical (same file, same resize) for decryption to work.
- `Palm.png` and `keys.npy` are ignored by Git; do not publish biometric data or derived keys.
- For attack tests, `encrypt()` is called internally so no pre-existing `encrypted.png` is required.
