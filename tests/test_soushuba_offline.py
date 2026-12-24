import unittest
import os
import runpy
from unittest.mock import Mock, patch

from soushuba import (
    SouShuBaClient,
    discover_forum_url,
    get_refresh_url,
    get_url,
    resolve_forum_url,
)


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

    @patch('soushuba.requests.get')
    def test_discovers_forum_after_variable_refresh_hops(self, get):
        first = Mock(
            url='https://example.invalid/',
            text='<meta http-equiv="refresh" content="0; url=/gateway">',
        )
        second = Mock(
            url='https://example.invalid/gateway',
            text='<meta http-equiv="refresh" content="0; url=/landing">',
        )
        third = Mock(
            url='https://example.invalid/landing',
            text='<a href="/forum.php">搜书吧</a>',
        )
        get.side_effect = (first, second, third)

        self.assertEqual(
            discover_forum_url('example.invalid'),
            'https://example.invalid/forum.php',
        )
        self.assertEqual(get.call_args_list[0].args[0], 'http://example.invalid')

    @patch('soushuba.requests.get')
    def test_accepts_direct_forum_redirect(self, get):
        get.return_value = Mock(
            url='https://forum.example.invalid/forum.php',
            text='<html></html>',
        )

        self.assertEqual(
            discover_forum_url('example.invalid'),
            'https://forum.example.invalid/forum.php',
        )

    @patch('soushuba.requests.get')
    def test_parses_refresh_from_403_response(self, get):
        blocked = Mock(
            status_code=403,
            url='http://example.invalid/',
            text='<meta http-equiv="refresh" content="0; url=https://forum.example.invalid/forum.php">',
        )
        forum = Mock(
            status_code=200,
            url='https://forum.example.invalid/forum.php',
            text='<html></html>',
        )
        get.side_effect = (blocked, forum)

        self.assertEqual(
            discover_forum_url('example.invalid'),
            'https://forum.example.invalid/forum.php',
        )

    @patch('soushuba.requests.get')
    def test_accepts_configured_discuz_host_directly(self, get):
        get.return_value = Mock(
            status_code=200,
            text='<input name="formhash" value="abc123">',
        )

        self.assertEqual(resolve_forum_url('forum.example.invalid'), 'https://forum.example.invalid')
        self.assertIn('/member.php?', get.call_args.args[0])

    @patch.dict(os.environ, {'GITHUB_ACTIONS': 'true'}, clear=True)
    def test_missing_action_configuration_exits_before_network(self):
        with patch('soushuba.requests.get') as get, self.assertRaises(SystemExit):
            runpy.run_module('soushuba', run_name='__main__')
        get.assert_not_called()
