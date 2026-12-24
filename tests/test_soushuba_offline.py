import unittest
from unittest.mock import Mock, patch

from soushuba import SouShuBaClient, get_refresh_url, get_url


class SouShuBaOfflineTests(unittest.TestCase):
    @patch('soushuba.requests.get')
    def test_refresh_url_resolves_relative_url_case_insensitively(self, get):
        get.return_value.url = 'https://example.invalid/start'
        get.return_value.text = '<meta HTTP-EQUIV="Refresh" content="0; URL=\'/forum/\'">'

        self.assertEqual(get_refresh_url('https://example.invalid'), 'https://example.invalid/forum/')

    @patch('soushuba.requests.get')
    def test_forum_link_resolves_relative_href(self, get):
        get.return_value.url = 'https://example.invalid/landing/'
        get.return_value.content = '<a href="../forum.php"> 搜书吧 </a>'

        self.assertEqual(get_url('https://example.invalid'), 'https://example.invalid/forum.php')

    def test_login_tokens_are_parsed_without_attribute_order_assumptions(self):
        client = SouShuBaClient('example.invalid', 'user', 'password')
        response = Mock(status_code=200, text=(
            '<div class="message" id="main_messaqge_abc123"></div>'
            '<input value="form123" name="formhash" type="hidden">'
        ))
        client.session.get = Mock(return_value=response)

        self.assertEqual(client.login_form_hash(), ('abc123', 'form123'))

    def test_non_200_login_response_cannot_be_marked_successful(self):
        client = SouShuBaClient('example.invalid', 'user', 'password')
        client.login_form_hash = Mock(return_value=('abc123', 'form123'))
        client.session.post = Mock(return_value=Mock(status_code=500, text='succeed'))

        with self.assertRaises(ValueError):
            client.login()
