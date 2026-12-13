package crypto

import (
	"crypto/aes"
	"crypto/cipher"
	"crypto/rand"
	"encoding/base64"
	"errors"
	"fmt"
	"io"
)

// TokenCipher provides server-side AES-256-GCM authenticated encryption (AEAD)
// for third-party OAuth2 tokens stored at rest (SEC-CRYPTO).
type TokenCipher struct {
	aead cipher.AEAD
}

// NewTokenCipher creates a TokenCipher from a 32-byte (AES-256) key.
func NewTokenCipher(key []byte) (*TokenCipher, error) {
	if len(key) != 32 {
		return nil, fmt.Errorf("invalid AES-256 key length: got %d bytes, expected 32", len(key))
	}
	block, err := aes.NewCipher(key)
	if err != nil {
		return nil, fmt.Errorf("create AES cipher: %w", err)
	}
	aead, err := cipher.NewGCM(block)
	if err != nil {
		return nil, fmt.Errorf("create GCM AEAD: %w", err)
	}
	return &TokenCipher{aead: aead}, nil
}

// Encrypt encrypts plaintext using a fresh random nonce and binds associatedData (e.g. userID:provider)
// so ciphertext cannot be transplanted across users or providers.
func (c *TokenCipher) Encrypt(plaintext string, associatedData string) (string, error) {
	nonce := make([]byte, c.aead.NonceSize())
	if _, err := io.ReadFull(rand.Reader, nonce); err != nil {
		return "", fmt.Errorf("generate nonce: %w", err)
	}
	sealed := c.aead.Seal(nonce, nonce, []byte(plaintext), []byte(associatedData))
	return base64.StdEncoding.EncodeToString(sealed), nil
}

// Decrypt verifies the authentication tag and decrypts the token.
// Any tampering with the ciphertext or associatedData returns an error.
func (c *TokenCipher) Decrypt(encoded string, associatedData string) (string, error) {
	raw, err := base64.StdEncoding.DecodeString(encoded)
	if err != nil {
		return "", fmt.Errorf("decode ciphertext: %w", err)
	}
	nonceSize := c.aead.NonceSize()
	if len(raw) < nonceSize {
		return "", errors.New("ciphertext too short")
	}
	nonce, ciphertext := raw[:nonceSize], raw[nonceSize:]
	plain, err := c.aead.Open(nil, nonce, ciphertext, []byte(associatedData))
	if err != nil {
		return "", fmt.Errorf("AEAD authentication failed (tampered or wrong AAD): %w", err)
	}
	return string(plain), nil
}
