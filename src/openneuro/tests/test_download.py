"""Test downloading and authentication."""

import asyncio
import json
from pathlib import Path
from unittest import mock

import pytest

import openneuro
import openneuro._config
from openneuro import download

dataset_id_aws = "ds000246"
tag_aws = "1.0.0"
include_aws = "sub-0001/anat"
exclude_aws = []

dataset_id_on = "ds000117"
tag_on = None
include_on = "sub-16/ses-meg"
exclude_on = "*.fif"  # save GBs of downloads

invalid_tag = "abcdefg"


@pytest.mark.parametrize(
    ("dataset_id", "tag", "include", "exclude"),
    [
        (dataset_id_aws, tag_aws, include_aws, exclude_aws),
        (dataset_id_on, tag_on, include_on, exclude_on),
    ],
)
def test_download(tmp_path: Path, dataset_id, tag, include, exclude):
    """Test downloading some files."""
    download(
        dataset=dataset_id,
        tag=tag,
        target_dir=tmp_path,
        include=include,
        exclude=exclude,
    )


def test_download_invalid_tag(
    tmp_path: Path, dataset_id=dataset_id_aws, invalid_tag=invalid_tag
):
    """Test handling of a non-existent tag."""
    with pytest.raises(RuntimeError, match="snapshot.*does not exist"):
        download(dataset=dataset_id, tag=invalid_tag, target_dir=tmp_path)


def test_resume_download(tmp_path: Path):
    """Test resuming of a dataset download."""
    dataset = "ds000246"
    tag = "1.0.0"
    include = ["CHANGES"]
    download(dataset=dataset, tag=tag, target_dir=tmp_path, include=include)

    # Download some more files
    include = ["sub-0001/meg/*.jpg"]
    download(dataset=dataset, tag=tag, target_dir=tmp_path, include=include)

    # Download from a different revision / tag
    new_tag = "00001"
    include = ["CHANGES"]
    with pytest.raises(FileExistsError, match=f"revision {tag} exists"):
        download(dataset=dataset, tag=new_tag, target_dir=tmp_path, include=include)

    # Try to "resume" from a different dataset
    new_dataset = "ds000117"
    with pytest.raises(RuntimeError, match="existing dataset.*appears to be different"):
        download(dataset=new_dataset, target_dir=tmp_path, include=include)

    # Remove "DatasetDOI" from JSON
    json_path = tmp_path / "dataset_description.json"
    with json_path.open("r", encoding="utf-8") as f:
        dataset_json = json.load(f)

    del dataset_json["DatasetDOI"]
    with json_path.open("w", encoding="utf-8") as f:
        json.dump(dataset_json, f)

    with pytest.raises(RuntimeError, match=r'does not contain "DatasetDOI"'):
        download(dataset=dataset, target_dir=tmp_path)

    # We should be able to resume a download even if "datset_description.jon"
    # is missing
    json_path.unlink()
    include = ["sub-0001/meg/sub-0001_coordsystem.json"]
    download(dataset=dataset, tag=tag, target_dir=tmp_path, include=include)


def test_ds000248(tmp_path: Path):
    """Test a dataset for that we ship default excludes."""
    dataset = "ds000248"
    download(dataset=dataset, include=["participants.tsv"], target_dir=tmp_path)


def test_doi_handling(tmp_path: Path):
    """Test that we can handle DOIs that start with 'doi:`."""
    dataset = "ds000248"
    download(dataset=dataset, include=["participants.tsv"], target_dir=tmp_path)

    # Now inject a `doi:` prefix into the DOI
    dataset_description_path = tmp_path / "dataset_description.json"
    dataset_description_text = dataset_description_path.read_text(encoding="utf-8")
    dataset_description = json.loads(dataset_description_text)
    # Make sure we can dumps to get the same thing back (if they change their
    # indent 4->8 for example, we might try to resume our download of the file
    # and things will break in a challenging way)
    dataset_description_rt = json.dumps(dataset_description, indent=4)
    assert dataset_description_text == dataset_description_rt
    # Ensure the dataset doesn't already have the problematic prefix, then add
    assert not dataset_description["DatasetDOI"].startswith("doi:")
    dataset_description["DatasetDOI"] = "doi:" + dataset_description["DatasetDOI"]
    dataset_description_path.write_text(
        data=json.dumps(dataset_description, indent=4), encoding="utf-8"
    )

    # Try to download again
    download(dataset=dataset, include=["participants.tsv"], target_dir=tmp_path)


def test_restricted_dataset(tmp_path: Path, openneuro_token: str):
    """Test downloading a restricted dataset."""
    with mock.patch.object(openneuro._config, "CONFIG_PATH", tmp_path / ".openneuro"):
        with mock.patch("getpass.getpass", lambda _: openneuro_token):
            openneuro._config.init_config()

        # This is a restricted dataset that is only available if the API token
        # was used correctly.
        download(dataset="ds006412", include="README.txt", target_dir=tmp_path)

    assert (tmp_path / "README.txt").exists()


def test_download_resume_after_interrupt(tmp_path: Path):
    """Test resuming download after interruption."""
    dataset = "ds000246"
    tag = "1.0.0"
    include = ["sub-0001/anat", "sub-0001/meg/*.jpg"]

    # Mock KeyboardInterrupt during download
    original_download_files = openneuro._download._download_files

    interrupt_called = False

    async def mock_download_files(*args, **kwargs):
        nonlocal interrupt_called
        if not interrupt_called:
            interrupt_called = True
            # Simulate interrupt after some progress
            await asyncio.sleep(0.1)  # Let some tasks start
            raise KeyboardInterrupt()
        else:
            # Resume normally
            return await original_download_files(*args, **kwargs)

    with mock.patch("openneuro._download._download_files", side_effect=mock_download_files):
        # First attempt - should be interrupted
        with pytest.raises(KeyboardInterrupt):
            download(dataset=dataset, tag=tag, target_dir=tmp_path, include=include)

    # Check that progress file was created
    progress_file = tmp_path / ".openneuro_download_progress.json"
    assert progress_file.exists()

    # Second attempt - should resume from progress
    download(dataset=dataset, tag=tag, target_dir=tmp_path, include=include)

    # Progress file should be cleaned up after successful completion
    assert not progress_file.exists()

    # Verify some files were downloaded
    assert any((tmp_path / "sub-0001").rglob("*.jpg"))


def test_download_different_dataset_clears_progress(tmp_path: Path):
    """Test that downloading a different dataset clears old progress."""
    # Create fake progress file for different dataset
    progress_file = tmp_path / ".openneuro_download_progress.json"
    progress_data = {
        "dataset": "ds000999",
        "tag": "1.0.0",
        "completed_files": ["fake_file.txt"],
        "in_progress_files": []
    }
    progress_file.write_text(json.dumps(progress_data))

    # Download different dataset
    dataset = "ds000246"
    tag = "1.0.0"
    include = ["CHANGES"]

    download(dataset=dataset, tag=tag, target_dir=tmp_path, include=include)

    # Progress file should be gone (different dataset)
    assert not progress_file.exists()
    assert (tmp_path / "CHANGES").exists()
