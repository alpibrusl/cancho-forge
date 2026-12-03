# The proxy's `405 route.method` has no `Allow` header

## What happens

A request whose path matches a route but whose method no matching route allows is refused `405` with rule `route.method`. The response has no `Allow` header, so the client is told the method is not allowed but not which ones are.

(The admin listener's own 405, `admin.method`, does carry `Allow: GET`. This report is about the proxy listener's 405, which comes from route selection and is a different response.)

## How to see it

Deploy with one route restricted by method:

    [[route]]
    name = "static"
    path_prefix = "/static"
    methods = ["GET", "HEAD"]
    upstream = "up"

and send

    DELETE /static/a HTTP/1.1
    Host: a

Observed:

    HTTP/1.1 405 Method Not Allowed
    Content-Type: application/problem+json
    Content-Length: 123
    X-Request-Id: ...
    Connection: close

Expected: the same response with an `Allow` header naming the methods the routes matching that host and path accept, here `Allow: GET, HEAD` (the order of the methods does not matter).

## What the specification and the documentation say

- RFC 9110 section 15.5.6: "The origin server MUST generate an Allow header field in a 405 response containing a list of the target resource's currently supported methods."
- `docs/routes.md` section 3, rule 3: "A path some route matches but no route allows the method for is 405 `route.method`". The set of methods is known to the gateway: it is the union of `methods` over the routes of the request's host set whose prefix matches the path.
- The repository already applies RFC 9110 15.5.6 to the admin listener's 405; the proxy listener's is the one left without it.

## Done when

- A `405 route.method` response carries exactly one `Allow` header listing the methods accepted by the routes that match the request's host and path (each method once), and nothing else about the response changes.
- When two routes share a prefix with disjoint methods (for example one `GET`, one `POST`), a third method gets an `Allow` naming both.
- Other refusals (404 `route.none`, the admin 405) are unchanged.
- A test covers the `Allow` header of a `route.method` refusal.
