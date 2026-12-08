import base64
from typing import Any
from uuid import uuid4

import pytest
from redis.exceptions import ConnectionError as RedisConnectionError

from src.hooks.crypto import (
    WebhookCipherNotConfiguredError,
    WebhookSecretCipher,
    WebhookSecretCipherError,
)
from src.hooks.deduplicator import HybridEventDeduplicator
from src.hooks.lock import RedisHookLock
from src.repositories.hook_repository import InMemoryHookRepository


class FakeRedis:
    """Minimal async Redis fake supporting SET NX EX, DELETE, and Lua lock release."""

    def __init__(self, *, fail: bool = False) -> None:
        self.fail = fail
        self.store: dict[str, str] = {}
        self.ttls: dict[str, int] = {}

    async def set(self, key: str, value: str, *, nx: bool = False, ex: int | None = None) -> bool:
        if self.fail:
            raise RedisConnectionError("Simulated Redis outage")
        if nx and key in self.store:
            return False
        self.store[key] = value
        if ex is not None:
            self.ttls[key] = ex
        return True

    async def delete(self, key: str) -> int:
        if self.fail:
            raise RedisConnectionError("Simulated Redis outage")
        return 1 if self.store.pop(key, None) is not None else 0

    async def eval(self, _script: str, _numkeys: int, key: str, expected_val: str) -> int:
        if self.fail:
            raise RedisConnectionError("Simulated Redis outage")
        if self.store.get(key) == expected_val:
            del self.store[key]
            return 1
        return 0


class FailingEventStore:
    async def claim_event(self, **_kwargs: Any) -> int | None:
        raise RuntimeError("Simulated DB failure")

    async def attach_execution_log(self, _hook_event_id: int, _execution_log_id: int) -> None:
        return None


@pytest.mark.asyncio
async def test_hybrid_deduplicator_claims_once_and_blocks_redis_duplicate() -> None:
    repo = InMemoryHookRepository()
    redis = FakeRedis()
    dedup = HybridEventDeduplicator(event_store=repo, redis_client=redis, ttl_sec=3600)
    hook_id = uuid4()

    first = await dedup.try_claim(hook_id=hook_id, event_hash="abc123", event_id="evt-1", source="poll")
    second = await dedup.try_claim(hook_id=hook_id, event_hash="abc123", event_id="evt-1", source="poll")

    assert first.claimed is True
    assert first.layer == "claimed"
    assert first.hook_event_id == 1
    assert second.claimed is False
    assert second.layer == "redis_duplicate"
    assert second.hook_event_id is None


@pytest.mark.asyncio
async def test_hybrid_deduplicator_falls_back_to_db_after_redis_restart() -> None:
    repo = InMemoryHookRepository()
    redis = FakeRedis()
    dedup = HybridEventDeduplicator(event_store=repo, redis_client=redis, ttl_sec=3600)
    hook_id = uuid4()

    first = await dedup.try_claim(hook_id=hook_id, event_hash="hash-1", event_id="e1", source="webhook")
    assert first.claimed is True

    # Simulate Redis flush / eviction
    redis.store.clear()

    second = await dedup.try_claim(hook_id=hook_id, event_hash="hash-1", event_id="e1", source="webhook")
    assert second.claimed is False
    assert second.layer == "db_duplicate"


@pytest.mark.asyncio
async def test_hybrid_deduplicator_degrades_gracefully_when_redis_down() -> None:
    repo = InMemoryHookRepository()
    redis = FakeRedis(fail=True)
    dedup = HybridEventDeduplicator(event_store=repo, redis_client=redis)
    hook_id = uuid4()

    first = await dedup.try_claim(hook_id=hook_id, event_hash="h-down", event_id="e1", source="poll")
    second = await dedup.try_claim(hook_id=hook_id, event_hash="h-down", event_id="e1", source="poll")

    assert first.claimed is True
    assert first.layer == "claimed_degraded"
    assert second.claimed is False
    assert second.layer == "db_duplicate"


@pytest.mark.asyncio
async def test_hybrid_deduplicator_rolls_back_redis_key_on_db_error() -> None:
    redis = FakeRedis()
    dedup = HybridEventDeduplicator(event_store=FailingEventStore(), redis_client=redis)
    hook_id = uuid4()

    with pytest.raises(RuntimeError, match="Simulated DB failure"):
        await dedup.try_claim(hook_id=hook_id, event_hash="h-err", event_id="e1", source="poll")

    assert redis.store == {}


@pytest.mark.asyncio
async def test_hybrid_deduplicator_isolates_different_hooks() -> None:
    repo = InMemoryHookRepository()
    redis = FakeRedis()
    dedup = HybridEventDeduplicator(event_store=repo, redis_client=redis)
    hook_a, hook_b = uuid4(), uuid4()

    res_a = await dedup.try_claim(hook_id=hook_a, event_hash="same-hash", event_id="e1", source="webhook")
    res_b = await dedup.try_claim(hook_id=hook_b, event_hash="same-hash", event_id="e1", source="webhook")

    assert res_a.claimed is True
    assert res_b.claimed is True


@pytest.mark.asyncio
async def test_redis_hook_lock_prevents_concurrent_acquisition_and_releases() -> None:
    redis = FakeRedis()
    lock = RedisHookLock(redis, lease_sec=30)
    hook_id = uuid4()

    async with lock.acquire(hook_id) as acquired_outer:
        assert acquired_outer is True
        async with lock.acquire(hook_id) as acquired_inner:
            assert acquired_inner is False

    # After release, lock can be acquired again
    async with lock.acquire(hook_id) as acquired_again:
        assert acquired_again is True


@pytest.mark.asyncio
async def test_redis_hook_lock_degrades_when_redis_unavailable() -> None:
    redis = FakeRedis(fail=True)
    lock = RedisHookLock(redis, lease_sec=30)

    async with lock.acquire(uuid4()) as acquired:
        assert acquired is True


def test_webhook_secret_cipher_roundtrip_and_tamper_detection() -> None:
    cipher = WebhookSecretCipher("super-secret-test-key-material")
    hook_id = uuid4()
    other_hook_id = uuid4()
    plaintext = cipher.generate_secret()

    bundle = cipher.encrypt(hook_id, plaintext)
    assert bundle.ciphertext_b64 != plaintext
    assert plaintext not in bundle.ciphertext_b64
    assert bundle.secret_hash == cipher.hash_secret(plaintext)

    # Valid decryption
    assert cipher.decrypt(hook_id, bundle.ciphertext_b64, bundle.nonce_b64) == plaintext

    # Swapping ciphertext to another hook_id fails AAD verification
    with pytest.raises(WebhookSecretCipherError):
        cipher.decrypt(other_hook_id, bundle.ciphertext_b64, bundle.nonce_b64)

    # 1-byte ciphertext tampering is detected and rejected
    raw_ct = bytearray(base64.b64decode(bundle.ciphertext_b64))
    raw_ct[0] ^= 0xFF
    tampered_b64 = base64.b64encode(bytes(raw_ct)).decode("ascii")
    with pytest.raises(WebhookSecretCipherError):
        cipher.decrypt(hook_id, tampered_b64, bundle.nonce_b64)


def test_webhook_secret_cipher_fails_fast_when_unconfigured() -> None:
    cipher = WebhookSecretCipher("")
    with pytest.raises(WebhookCipherNotConfiguredError):
        cipher.encrypt(uuid4(), "secret")
