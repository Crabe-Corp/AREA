package crypto

import (
	"encoding/base64"
	"strings"
	"testing"
)

func TestTokenCipher_RoundTripAndTamperDetection(t *testing.T) {
	key := []byte("0123456789abcdef0123456789abcdef") // 32 bytes for AES-256
	c, err := NewTokenCipher(key)
	if err != nil {
		t.Fatalf("NewTokenCipher failed: %v", err)
	}

	secret := "ya29.a0AfH6SM_example_oauth_access_token"
	aad := "user-42:google"

	encrypted, err := c.Encrypt(secret, aad)
	if err != nil {
		t.Fatalf("Encrypt failed: %v", err)
	}
	if strings.Contains(encrypted, secret) {
		t.Fatal("encrypted output must not contain plaintext token")
	}

	decrypted, err := c.Decrypt(encrypted, aad)
	if err != nil {
		t.Fatalf("Decrypt failed: %v", err)
	}
	if decrypted != secret {
		t.Fatalf("expected %q, got %q", secret, decrypted)
	}

	// Wrong AAD (e.g. transplanting token to another user) must fail
	if _, err := c.Decrypt(encrypted, "user-99:google"); err == nil {
		t.Fatal("expected decryption with wrong AAD to fail")
	}

	// Altering one byte of ciphertext must fail AEAD verification (SEC-CRYPTO)
	raw, _ := base64.StdEncoding.DecodeString(encrypted)
	raw[len(raw)-1] ^= 0x01
	tampered := base64.StdEncoding.EncodeToString(raw)
	if _, err := c.Decrypt(tampered, aad); err == nil {
		t.Fatal("expected tampered ciphertext to be rejected")
	}
}
