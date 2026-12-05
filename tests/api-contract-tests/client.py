"""
Lightweight In-Memory ASGI Test Client
Provides requests-like interface for synchronous testing of FastAPI applications
without requiring external network bindings or third-party dependencies.
"""

import asyncio
import json
from typing import Dict, Any, Optional

class Response:
    def __init__(self, status_code: int, headers: list, body: bytes):
        self.status_code = status_code
        self.headers = {k.decode('latin1').lower(): v.decode('latin1') for k, v in headers}
        self.content = body

    def json(self) -> Any:
        if not self.content:
            return None
        return json.loads(self.content.decode('utf-8'))

    @property
    def text(self) -> str:
        return self.content.decode('utf-8', errors='replace')

class TestClient:
    def __init__(self, app):
        self.app = app

    def _call(self, method: str, path: str, headers: Optional[Dict[str, str]] = None, json_data: Any = None) -> Response:
        headers = headers or {}
        raw_headers = [(k.lower().encode('latin1'), v.encode('latin1')) for k, v in headers.items()]
        body = b''
        if json_data is not None:
            body = json.dumps(json_data).encode('utf-8')
            raw_headers.append((b'content-type', b'application/json'))
        raw_headers.append((b'content-length', str(len(body)).encode('latin1')))
        raw_headers.append((b'host', b'localhost:8000'))

        query_string = b''
        if '?' in path:
            path_part, qs = path.split('?', 1)
            path = path_part
            query_string = qs.encode('latin1')

        scope = {
            'type': 'http',
            'http_version': '1.1',
            'method': method.upper(),
            'path': path,
            'raw_path': path.encode('latin1'),
            'query_string': query_string,
            'headers': raw_headers,
            'client': ('127.0.0.1', 54321),
            'server': ('127.0.0.1', 8000),
            'scheme': 'http',
            'state': {}
        }

        status = 200
        res_headers = []
        body_parts = []

        async def receive():
            return {'type': 'http.request', 'body': body, 'more_body': False}

        async def send(message):
            nonlocal status, res_headers
            if message['type'] == 'http.response.start':
                status = message['status']
                res_headers = message['headers']
            elif message['type'] == 'http.response.body':
                body_parts.append(message.get('body', b''))

        asyncio.run(self.app(scope, receive, send))
        return Response(status, res_headers, b''.join(body_parts))

    def get(self, path: str, headers: Optional[Dict[str, str]] = None) -> Response:
        return self._call('GET', path, headers=headers)

    def post(self, path: str, json: Any = None, headers: Optional[Dict[str, str]] = None) -> Response:
        return self._call('POST', path, headers=headers, json_data=json)

    def delete(self, path: str, headers: Optional[Dict[str, str]] = None) -> Response:
        return self._call('DELETE', path, headers=headers)
