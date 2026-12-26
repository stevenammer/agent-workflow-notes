"""Places a secret hides without NAME=value, and harmless lines that must stay readable. All values are fake."""
import unittest
from dispatch import redact_text

FAKE = "Zq7" + "Xw9" + "Kp4" + "Lm2" + "Rt8"


class Misses(unittest.TestCase):
    def gone(self, line):
        self.assertNotIn(FAKE, redact_text(line))

    def test_01_flag_with_space(self): self.gone("deploy --password " + FAKE)
    def test_02_curl_user_flag(self): self.gone("curl -u admin:" + FAKE + " https://example.invalid")
    def test_03_api_key_header(self): self.gone("Authorization: Token " + FAKE)
    def test_04_url_query(self): self.gone("GET https://example.invalid/v1?auth=" + FAKE)
    def test_05_pwd_name(self): self.gone("DB_PWD=" + FAKE)
    def test_06_credential_name(self): self.gone("credential: " + FAKE)
    def test_07_url_token_as_user(self): self.gone("git clone https://" + FAKE + "@example.invalid/r.git")
    def test_08_prose(self): self.gone("the password is " + FAKE)
    def test_09_signed_url(self): self.gone("https://example.invalid/f?X-Amz-Signature=" + FAKE)
    def test_10_stripe_style_key(self): self.gone("using key " + "sk" + "_live_" + FAKE)


class Damage(unittest.TestCase):
    def kept(self, line):
        self.assertEqual(redact_text(line), line)

    def test_11_tokenizer_setting(self): self.kept("eos_token: </s>")
    def test_12_password_policy(self): self.kept("password_min_length=12")
    def test_13_secret_name_reference(self): self.kept("secret_name: build-config")
    def test_14_plain_english(self): self.kept("Use basic formatting for this page")
    def test_15_model_name(self): self.kept("loading sk-learn pipeline")


if __name__ == "__main__":
    unittest.main()
