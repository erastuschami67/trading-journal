from concurrent.futures import ThreadPoolExecutor

from threading import Barrier, Event, Lock

import pytest

import auth

from argon2.exceptions import (
    HashingError,
    VerificationError,
    InvalidHashError,
)


TEST_PASSWORD = "TemporaryConcurrencyPassword123!"


# Verify that hashing and verification share
# the same concurrency limit.

def test_concurrent_password_operations(monkeypatch):

    workers = 6

    active = 0

    peak = 0

    lock = Lock()

    start_barrier = Barrier(workers + 1)

    two_active = Event()

    third_active = Event()

    release = Event()

    class TrackingHasher:

        def operation(self, result):

            nonlocal active, peak

            with lock:

                active += 1

                peak = max(peak, active)

                if active == 2:

                    two_active.set()

                if active > 2:

                    third_active.set()

            try:

                assert release.wait(timeout=10)

                return result

            finally:

                with lock:

                    active -= 1

        def hash(self, password):

            return self.operation("test-hash")

        def verify(self, password_hash, password):

            return self.operation(True)

    monkeypatch.setattr(
        auth,
        "password_hasher",
        TrackingHasher(),
    )

    def worker(index):

        start_barrier.wait(timeout=10)

        if index % 2 == 0:

            return auth.hash_password(TEST_PASSWORD)

        return auth.verify_password(
            TEST_PASSWORD,
            "test-hash",
        )

    with ThreadPoolExecutor(
        max_workers=workers
    ) as executor:

        futures = [
            executor.submit(worker, index)
            for index in range(workers)
        ]

        try:

            start_barrier.wait(timeout=10)

            assert two_active.wait(timeout=5)

            assert not third_active.wait(timeout=0.3)

        finally:

            release.set()

        results = [
            future.result(timeout=10)
            for future in futures
        ]

    assert peak == 2

    assert active == 0

    assert results.count("test-hash") == 3

    assert results.count(True) == 3


# Verify semaphore permits are not leaked.

def assert_all_slots_available():

    semaphore = auth.password_operation_slots

    acquired = 0

    try:

        for _ in range(
            auth.MAX_CONCURRENT_PASSWORD_OPERATIONS
        ):

            assert semaphore.acquire(
                blocking=False
            )

            acquired += 1

        assert not semaphore.acquire(
            blocking=False
        )

    finally:

        for _ in range(acquired):

            semaphore.release()


# Hashing exceptions must release acquired slots.

def test_hash_failure_releases_slot(monkeypatch):

    class FailingHasher:

        def hash(self, password):

            raise HashingError(
                "Simulated hashing failure"
            )

    monkeypatch.setattr(
        auth,
        "password_hasher",
        FailingHasher(),
    )

    with pytest.raises(HashingError):

        auth.hash_password(TEST_PASSWORD)

    assert_all_slots_available()


# Verification exceptions must release acquired slots.

@pytest.mark.parametrize(
    "exception",
    [
        VerificationError,
        InvalidHashError,
    ],
)
def test_verification_failure_releases_slot(
    monkeypatch,
    exception,
):

    class FailingHasher:

        def verify(self, password_hash, password):

            raise exception(
                "Simulated verification failure"
            )

    monkeypatch.setattr(
        auth,
        "password_hasher",
        FailingHasher(),
    )

    assert auth.verify_password(
        TEST_PASSWORD,
        "invalid-hash",
    ) is False

    assert_all_slots_available()


# Verify real Argon2 operations under concurrency.

def test_real_concurrent_password_operations():

    def worker(index):

        password = f"{TEST_PASSWORD}{index}"

        hashed = auth.hash_password(password)

        return (
            hashed.startswith("$argon2id$")
            and auth.verify_password(
                password,
                hashed,
            )
            and not auth.verify_password(
                "incorrect-password",
                hashed,
            )
        )

    with ThreadPoolExecutor(
        max_workers=4
    ) as executor:

        results = list(
            executor.map(worker, range(4))
        )

    assert all(results)

    assert_all_slots_available()