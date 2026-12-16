
import h5py
from pathlib import Path
from scipy.io import whosmat

# Project paths
ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "Raw_Data" / "MDS1" / "S101_ex1.mat"

SAMPLE_RATE = 1926


def main():

    print("=" * 70)
    print("MEGANE PRO DATASET INSPECTION")
    print("=" * 70)

    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_FILE}")

    size_gb = DATA_FILE.stat().st_size / (1024 ** 3)

    print(f"\nFile: {DATA_FILE.name}")
    print(f"Size: {size_gb:.3f} GB")
    print(f"Location: {DATA_FILE}")

    # Read MATLAB header
    with open(DATA_FILE, "rb") as file:
        header = file.read(128)

    print("\nMATLAB HEADER:")
    print(header[:116].decode("ascii", errors="replace").strip())

    print("\n" + "=" * 70)
    print("VARIABLE INFORMATION")
    print("=" * 70)

    if h5py.is_hdf5(DATA_FILE):

        print("\nFormat: MATLAB v7.3 / HDF5")

        with h5py.File(DATA_FILE, "r") as file:

            def inspect(name, obj):

                if isinstance(obj, h5py.Dataset):

                    print(
                        f"{name:35} | "
                        f"Shape: {str(obj.shape):25} | "
                        f"Type: {obj.dtype}"
                    )

            file.visititems(inspect)

    else:

        print("\nFormat: Traditional MATLAB MAT file")

        variables = whosmat(str(DATA_FILE))

        for name, shape, dtype in variables:

            print(
                f"{name:35} | "
                f"Shape: {str(shape):25} | "
                f"Type: {dtype}"
            )

        # Display important EMG information
        emg_info = next(
            (item for item in variables if item[0] == "emg"),
            None
        )

        if emg_info:

            samples, channels = emg_info[1]

            duration = samples / SAMPLE_RATE

            print("\nEMG RECORDING SUMMARY")
            print(f"Samples          : {samples:,}")
            print(f"Channels         : {channels}")
            print(f"Sampling rate    : {SAMPLE_RATE} Hz")
            print(f"Duration         : {duration / 60:.2f} minutes")

    print("\n" + "=" * 70)
    print("INSPECTION COMPLETE")
    print("=" * 70)


if __name__ == "__main__":
    main()
