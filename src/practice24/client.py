"""Синхронный API-клиент по HTTP."""

from base64 import b64encode
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .schema import FIELDS, REPORT
from .xmlio import decode, element, parse, serialize


class ApiError(Exception):
    """Ответ HTTP с кодом ошибки."""

    def __init__(self, status, message, headers):
        super().__init__(message)
        self.status = status
        self.headers = headers


class ApiClient:
    """Вызывать методы модели через HTTP и декодировать XML."""

    def __init__(self, base_url, username, password, timeout=15):
        self.base_url = base_url.rstrip("/")
        token = b64encode(f"{username}:{password}".encode()).decode("ascii")
        self.authorization = f"Basic {token}"
        self.timeout = timeout

    def request(self, method, route, body=None, query=None):
        """Отправить HTTP-запрос и вернуть XML-элемент ответа."""
        url = f"{self.base_url}/api/{route}"
        if query is not None:
            url += "?" + urlencode(query)
        headers = {"Authorization": self.authorization,
                   "Accept": "application/xml"}
        if body is not None:
            headers["Content-Type"] = "application/xml; charset=utf-8"
        request = Request(url, data=body, headers=headers, method=method)
        try:
            with urlopen(request, timeout=self.timeout) as response:
                return parse(response.read())
        except HTTPError as error:
            with error:
                message = parse(error.read()).findtext("message")
            raise ApiError(error.code, message, error.headers) from None

    def create_entity(self, identifier, data):
        """Вызвать PUT /api/make-entity/{identifier}."""
        body = serialize(element("entity", data))
        root = self.request("PUT", f"make-entity/{identifier}", body)
        return decode(root, FIELDS["entity"])

    def delete_entity(self, identifier):
        """Вызвать POST /api/discard-entity."""
        body = serialize(element("entity", {"identifier": identifier}))
        root = self.request("POST", "discard-entity", body)
        return decode(root, FIELDS["entity"])

    def list_entity(self, filters):
        """Вызвать POST /api/list-entity."""
        body = serialize(element("filter", filters))
        root = self.request("POST", "list-entity", body)
        return [decode(row, FIELDS["entity"]) for row in root]

    def get_entity(self, identifier):
        """Вызвать GET /api/fetch-entity."""
        root = self.request("GET", "fetch-entity",
                            query={"identifier": identifier})
        return decode(root, FIELDS["entity"])

    def create_assignment(self, identifier, data):
        """Вызвать PUT /api/make-assignment/{identifier}."""
        body = serialize(element("assignment", data))
        root = self.request("PUT", f"make-assignment/{identifier}", body)
        return decode(root, FIELDS["assignment"])

    def delete_assignment(self, identifier):
        """Вызвать POST /api/discard-assignment."""
        body = serialize(element("assignment", {"identifier": identifier}))
        root = self.request("POST", "discard-assignment", body)
        return decode(root, FIELDS["assignment"])

    def list_assignment(self, entity, filters):
        """Вызвать POST /api/list-assignment/{entity}."""
        body = serialize(element("filter", filters))
        root = self.request("POST", f"list-assignment/{entity}", body)
        return [decode(row, FIELDS["assignment"]) for row in root]

    def get_assignment(self, identifier):
        """Вызвать GET /api/fetch-assignment."""
        root = self.request("GET", "fetch-assignment",
                            query={"identifier": identifier})
        return decode(root, FIELDS["assignment"])

    def list_feedback(self, assignment, filters):
        """Вызвать POST /api/list-feedback/{assignment}."""
        body = serialize(element("filter", filters))
        root = self.request("POST", f"list-feedback/{assignment}", body)
        return [decode(row, FIELDS["feedback"]) for row in root]

    def get_feedback(self, identifier):
        """Вызвать GET /api/fetch-feedback."""
        root = self.request("GET", "fetch-feedback",
                            query={"identifier": identifier})
        return decode(root, FIELDS["feedback"])

    def recent_feedback(self):
        """Вызвать POST /api/list-report."""
        root = self.request("POST", "list-report")
        return [decode(row, REPORT) for row in root]


