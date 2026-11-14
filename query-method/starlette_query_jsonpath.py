# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "httpx2>=2.6.0",
#     "python-jsonpath>=2.0,<3",
#     "starlette==1.7.0",
# ]
# ///
"""Starlette QUERY + JSONPathの実行例。

RFC 10008 Appendix A.6のJSONPath例を、DBなしの固定データで試す。
https://www.rfc-editor.org/rfc/rfc10008.html#name-more-query-formats
データは架空のerrataであり、実際のRFCの正誤情報ではない。

実行方法::

    uv run query-method/starlette_query_jsonpath.py

TestClientから次のリクエストを送り、検索結果とエラー応答をassertで確認する::

    QUERY /errata.json HTTP/1.1
    Content-Type: application/jsonpath
    Accept: application/json

    $..[?@.errata_status_code=="Rejected" && @.submit_date>"2024"]["doc-id"]

結果は ["RFC9535", "RFC10008"]。python-jsonpathのstrict=TrueでRFC 9535の
JSONPath式を評価し、選択された値をJSON配列で返す。該当なしの場合は空配列。
対応形式はAccept-Query: "application/jsonpath"で通知する。

Content-Typeなし、不正なJSONPath、不正なUTF-8は400、
非対応のContent-Typeは415を返す。
"""

import jsonpath
from jsonpath.exceptions import JSONPathError
from starlette.applications import Starlette
from starlette.endpoints import HTTPEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route
from starlette.testclient import TestClient


# Fictional errata for the example, not actual RFC errata records.
ERRATA = [
    {"doc-id": "RFC9535", "errata_status_code": "Rejected", "submit_date": "2024-02-22"},
    {"doc-id": "RFC9110", "errata_status_code": "Verified", "submit_date": "2024-06-01"},
    {"doc-id": "RFC8259", "errata_status_code": "Rejected", "submit_date": "2023-12-31"},
    {"doc-id": "RFC10008", "errata_status_code": "Rejected", "submit_date": "2026-06-01"},
]

# RFC 10008, Appendix A.6: identifiers of rejected errata submitted since 2024.
REJECTED_SINCE_2024 = '''$..[
    ?@.errata_status_code=="Rejected"
    && @.submit_date>"2024"
]["doc-id"]'''
QUERY_HEADERS = {"Accept-Query": '"application/jsonpath"'}


class Errata(HTTPEndpoint):
    async def query(self, request: Request) -> JSONResponse:
        content_type = request.headers.get("content-type")
        if content_type is None:
            return JSONResponse(
                {"detail": "Content-Type is required"}, status_code=400, headers=QUERY_HEADERS
            )
        if content_type.split(";", 1)[0].strip().lower() != "application/jsonpath":
            return JSONResponse(
                {"detail": "Use application/jsonpath"}, status_code=415, headers=QUERY_HEADERS
            )

        try:
            expression = (await request.body()).decode("utf-8")
            matches = jsonpath.findall(expression, ERRATA, strict=True)
        except (UnicodeDecodeError, JSONPathError):
            return JSONResponse(
                {"detail": "Invalid UTF-8 JSONPath expression"},
                status_code=400,
                headers=QUERY_HEADERS,
            )
        return JSONResponse(matches, headers=QUERY_HEADERS)


routes = [Route("/errata.json", Errata)]
app = Starlette(routes=routes)

if __name__ == "__main__":
    with TestClient(app) as client:
        response = client.query(
            "/errata.json",
            content=REJECTED_SINCE_2024,
            headers={"Content-Type": "application/jsonpath", "Accept": "application/json"},
        )
        assert response.status_code == 200
        assert response.json() == ["RFC9535", "RFC10008"]
        assert response.headers["content-type"] == "application/json"
        assert response.headers["accept-query"] == '"application/jsonpath"'
        print(response.json())

        # The body is evaluated as JSONPath, rather than matching a preset query.
        for expression, expected in [
            ('$[?@.errata_status_code=="Verified"]["doc-id"]', ["RFC9110"]),
            ('$[?@.submit_date<"2024"]["doc-id"]', ["RFC8259"]),
            ('$[?@.errata_status_code=="Reported"]', []),
        ]:
            result = client.query(
                "/errata.json", content=expression, headers={"Content-Type": "application/jsonpath"}
            )
            assert result.status_code == 200
            assert result.json() == expected

        for headers, content, status in [
            ({}, REJECTED_SINCE_2024, 400),
            ({"Content-Type": "application/json"}, REJECTED_SINCE_2024, 415),
            ({"Content-Type": "application/jsonpath"}, "$[", 400),
            ({"Content-Type": "application/jsonpath"}, b"\xff", 400),
        ]:
            assert client.query("/errata.json", content=content, headers=headers).status_code == status
