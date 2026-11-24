package crypto

import "testing"

func BenchmarkTokenCipher_Encrypt(b *testing.B) {
	c, err := NewTokenCipher([]byte("0123456789abcdef0123456789abcdef"))
	if err != nil {
		b.Fatal(err)
	}
	secret := "ya29.a0AfH6SM_example_oauth_access_token_payload"
	aad := "user-42:google"

	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		if _, err := c.Encrypt(secret, aad); err != nil {
			b.Fatal(err)
		}
	}
}

func BenchmarkTokenCipher_Decrypt(b *testing.B) {
	c, err := NewTokenCipher([]byte("0123456789abcdef0123456789abcdef"))
	if err != nil {
		b.Fatal(err)
	}
	aad := "user-42:google"
	enc, err := c.Encrypt("ya29.a0AfH6SM_example_oauth_access_token_payload", aad)
	if err != nil {
		b.Fatal(err)
	}

	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		if _, err := c.Decrypt(enc, aad); err != nil {
			b.Fatal(err)
		}
	}
}
