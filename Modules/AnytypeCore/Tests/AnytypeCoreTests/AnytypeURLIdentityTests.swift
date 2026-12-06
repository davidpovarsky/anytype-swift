import XCTest
import Foundation
import AnytypeCore

final class AnytypeURLIdentityTests: XCTestCase {
    func testEncodedQuerySeparatorsRemainInsideTheirOriginalItem() throws {
        let input = "https://example.com/read?source=book%26chapter%3D2&next=page%3Fnumber%3D3%23note"
        let value = try XCTUnwrap(AnytypeURL(string: input))
        let components = try XCTUnwrap(URLComponents(url: value.url, resolvingAgainstBaseURL: false))

        XCTAssertEqual(value.absoluteString, input)
        XCTAssertEqual(components.queryItems, [
            URLQueryItem(name: "source", value: "book&chapter=2"),
            URLQueryItem(name: "next", value: "page?number=3#note")
        ])
        XCTAssertNil(components.fragment)
        XCTAssertEqual(components.path, "/read")
    }

    func testEncodedPathSeparatorsDoNotCreateSegmentsQueryOrFragment() throws {
        let input = "https://example.com/book%2Fchapter%3Fverse%23note?edition=1"
        let components = try XCTUnwrap(AnytypeURL(string: input).flatMap {
            URLComponents(url: $0.url, resolvingAgainstBaseURL: false)
        })

        XCTAssertEqual(components.percentEncodedPath, "/book%2Fchapter%3Fverse%23note")
        XCTAssertEqual(components.queryItems, [URLQueryItem(name: "edition", value: "1")])
        XCTAssertNil(components.fragment)
        XCTAssertEqual(components.host, "example.com")
    }

    func testURLInitializerKeepsPersistedBookmarkRoundTripStructure() throws {
        // BookmarkService persists absoluteString; URLInputView and ProtobufSupport
        // subsequently reconstruct AnytypeURL(string:) from that exact value.
        let original = try XCTUnwrap(URL(string: "https://example.com/a%2Fb?source=A%26B%3DC%23D#note%23one"))
        let displayed = AnytypeURL(url: original)
        let restored = try XCTUnwrap(AnytypeURL(string: displayed.absoluteString))

        XCTAssertEqual(displayed.url, original)
        XCTAssertEqual(restored.url, original)
        XCTAssertEqual(displayed.absoluteString, "https://example.com/a%2Fb?source=A%26B%3DC%23D#note%23one")
    }

    func testMixedHebrewUnicodeRemainsReadableWithoutChangingQueryIdentity() throws {
        let input = "https://example.com/בְּרֵאשִׁית%2Fא?מקור=שבת%26עמוד%3Dב📖&lang=עברית#הערה%23א"
        // Use an explicit encoded URL so the native fixture does not encode the
        // existing percent escapes again while accepting raw Unicode.
        let original = try XCTUnwrap(URL(string: "https://example.com/%D7%91%D6%B0%D6%BC%D7%A8%D6%B5%D7%90%D7%A9%D6%B4%D7%81%D7%99%D7%AA%2F%D7%90?%D7%9E%D7%A7%D7%95%D7%A8=%D7%A9%D7%91%D7%AA%26%D7%A2%D7%9E%D7%95%D7%93%3D%D7%91%F0%9F%93%96&lang=%D7%A2%D7%91%D7%A8%D7%99%D7%AA#%D7%94%D7%A2%D7%A8%D7%94%23%D7%90"))
        let displayed = AnytypeURL(url: original)
        let restored = try XCTUnwrap(AnytypeURL(string: displayed.absoluteString))
        let components = try XCTUnwrap(URLComponents(url: restored.url, resolvingAgainstBaseURL: false))

        XCTAssertEqual(displayed.absoluteString, input)
        XCTAssertEqual(restored.url, original)
        XCTAssertEqual(components.queryItems, [
            URLQueryItem(name: "מקור", value: "שבת&עמוד=ב📖"),
            URLQueryItem(name: "lang", value: "עברית")
        ])
        XCTAssertEqual(components.fragment, "הערה#א")
    }

    func testLiteralPercentEscapesAreNotDecodedAgainDuringRoundTrip() throws {
        let input = "https://example.com/%252F/%25literal?value=%2526%253D%2523&literal=%25"
        let original = try XCTUnwrap(URL(string: input))
        let displayed = AnytypeURL(url: original)
        let restored = try XCTUnwrap(AnytypeURL(string: displayed.absoluteString))
        let components = try XCTUnwrap(URLComponents(url: restored.url, resolvingAgainstBaseURL: false))

        XCTAssertEqual(displayed.absoluteString, input)
        XCTAssertEqual(restored.url, original)
        XCTAssertEqual(components.percentEncodedPath, "/%252F/%25literal")
        XCTAssertEqual(components.queryItems, [
            URLQueryItem(name: "value", value: "%26%3D%23"),
            URLQueryItem(name: "literal", value: "%")
        ])
    }

    func testDuplicateEmptyAndFlagQueryItemsRetainOrderAndNames() throws {
        let input = "https://example.com/?a%26b=1&a%26b=&flag&=empty-name&key%3Dname=value"
        let original = try XCTUnwrap(URL(string: input))
        let parsed = try XCTUnwrap(AnytypeURL(string: input))
        let restored = try XCTUnwrap(AnytypeURL(string: AnytypeURL(url: original).absoluteString))
        let expected = [
            URLQueryItem(name: "a&b", value: "1"),
            URLQueryItem(name: "a&b", value: ""),
            URLQueryItem(name: "flag", value: nil),
            URLQueryItem(name: "", value: "empty-name"),
            URLQueryItem(name: "key=name", value: "value")
        ]

        for value in [parsed, restored] {
            XCTAssertEqual(URLComponents(url: value.url, resolvingAgainstBaseURL: false)?.queryItems, expected)
            XCTAssertNil(value.url.fragment)
        }
    }

    func testEncodedUserInfoDoesNotChangeAuthorityOrPasswordBoundary() throws {
        let input = "https://user%3Aname:pass%40word%2Fpart@example.com/document"
        let original = try XCTUnwrap(URL(string: input))
        let value = try XCTUnwrap(AnytypeURL(string: input))
        let restored = try XCTUnwrap(AnytypeURL(string: AnytypeURL(url: original).absoluteString))

        for url in [value.url, restored.url] {
            let components = try XCTUnwrap(URLComponents(url: url, resolvingAgainstBaseURL: false))
            XCTAssertEqual(components.user, "user:name")
            XCTAssertEqual(components.password, "pass@word/part")
            XCTAssertEqual(components.host, "example.com")
            XCTAssertEqual(components.path, "/document")
        }
    }

    func testRelativeURLDoesNotAcquireASchemeOrExtraPathSegment() throws {
        let input = "chapter%3Aone/section%2Ftwo?source=A%26B"
        let original = try XCTUnwrap(URL(string: input))
        let values = [
            try XCTUnwrap(AnytypeURL(string: input)),
            try XCTUnwrap(AnytypeURL(string: AnytypeURL(url: original).absoluteString))
        ]

        for value in values {
            let components = try XCTUnwrap(URLComponents(url: value.url, resolvingAgainstBaseURL: false))
            XCTAssertNil(components.scheme)
            XCTAssertNil(components.host)
            XCTAssertEqual(components.percentEncodedPath, "chapter%3Aone/section%2Ftwo")
            XCTAssertEqual(components.queryItems, [URLQueryItem(name: "source", value: "A&B")])
        }
    }

    func testNativeObjectLinkKeepsCaseSensitiveIdentityAndEncodedData() throws {
        let input = "anytype://object/bafyCaseSensitive%2Fchild?spaceId=Space%26Case&objectId=ID%3F42%23anchor"
        let original = try XCTUnwrap(URL(string: input))
        let displayed = AnytypeURL(url: original)
        let restored = try XCTUnwrap(AnytypeURL(string: displayed.absoluteString))
        let components = try XCTUnwrap(URLComponents(url: restored.url, resolvingAgainstBaseURL: false))

        XCTAssertEqual(restored.url, original)
        XCTAssertEqual(components.scheme, "anytype")
        XCTAssertEqual(components.host, "object")
        XCTAssertEqual(components.percentEncodedPath, "/bafyCaseSensitive%2Fchild")
        XCTAssertEqual(components.queryItems, [
            URLQueryItem(name: "spaceId", value: "Space&Case"),
            URLQueryItem(name: "objectId", value: "ID?42#anchor")
        ])
        XCTAssertNil(components.fragment)
    }

    func testEncodedControlCharactersRemainEncodedInEditableRepresentation() throws {
        let input = "https://example.com/line%0Abreak?value=one%0D%0Atwo%09three"
        let original = try XCTUnwrap(URL(string: input))
        let displayed = AnytypeURL(url: original)
        let restored = try XCTUnwrap(AnytypeURL(string: displayed.absoluteString))

        XCTAssertEqual(displayed.absoluteString, input)
        XCTAssertFalse(displayed.absoluteString.contains("\n"))
        XCTAssertFalse(displayed.absoluteString.contains("\r"))
        XCTAssertFalse(displayed.absoluteString.contains("\t"))
        XCTAssertEqual(restored.url, original)
    }

    func testEncodedPlusRemainsDistinctFromLiteralFormQueryPlus() throws {
        let input = "https://example.com/path?literal=a+b&escaped=a%2Bb"
        let original = try XCTUnwrap(URL(string: input))
        let displayed = AnytypeURL(url: original)
        let fromString = try XCTUnwrap(AnytypeURL(string: input))
        let restored = try XCTUnwrap(AnytypeURL(string: displayed.absoluteString))

        XCTAssertEqual(displayed.absoluteString, input)
        XCTAssertEqual(fromString.url, original)
        XCTAssertEqual(restored.url, original)
        XCTAssertEqual(URLComponents(url: restored.url, resolvingAgainstBaseURL: false)?.percentEncodedQuery,
                       "literal=a+b&escaped=a%2Bb")
    }

    func testEscapedDotsDoNotBecomeTraversalSegmentsInAnEditedLink() throws {
        let input = "https://example.com/books/%2E%2E/chapter?key=%252F"
        let original = try XCTUnwrap(URL(string: input))
        let displayed = AnytypeURL(url: original)
        let restored = try XCTUnwrap(AnytypeURL(string: displayed.absoluteString))

        XCTAssertEqual(displayed.absoluteString, input)
        XCTAssertEqual(restored.url, original)
        XCTAssertEqual(URLComponents(url: restored.url, resolvingAgainstBaseURL: false)?.percentEncodedPath,
                       "/books/%2E%2E/chapter")
    }

    func testOpaqueAndCustomSchemesKeepTheirOriginalEncodedData() throws {
        let inputs = [
            "mailto:author%2Bnotes@example.com?subject=Chapter%26note%3D1",
            "urn:example:Chapter%3AOne%2Fleaf?source=A%26B"
        ]
        for input in inputs {
            let original = try XCTUnwrap(URL(string: input))
            let displayed = AnytypeURL(url: original)
            let fromString = try XCTUnwrap(AnytypeURL(string: input))
            let restored = try XCTUnwrap(AnytypeURL(string: displayed.absoluteString))

            XCTAssertEqual(displayed.absoluteString, input)
            XCTAssertEqual(fromString.url, original)
            XCTAssertEqual(restored.url, original)
            XCTAssertNil(URLComponents(url: restored.url, resolvingAgainstBaseURL: false)?.host)
        }
    }

    func testEveryEscapedReservedCharacterKeepsTheNativeTarget() throws {
        let escapes = [
            "%3A", "%2F", "%3F", "%23", "%5B", "%5D", "%40", "%21", "%24",
            "%26", "%27", "%28", "%29", "%2A", "%2B", "%2C", "%3B", "%3D",
            "%25", "%5C", "%41"
        ]
        for escape in escapes {
            let input = "https://example.com/p" + escape + "admin%3D1?q=a" + escape + "b#note" + escape
            let original = try XCTUnwrap(URL(string: input))
            let parsed = try XCTUnwrap(AnytypeURL(string: input))
            let saved = AnytypeURL(url: original).absoluteString
            let restored = try XCTUnwrap(AnytypeURL(string: saved))

            XCTAssertEqual(parsed.url.absoluteString, input, escape)
            XCTAssertEqual(saved, input, escape)
            XCTAssertEqual(restored.url, original, escape)
        }
    }

    func testLiteralInvalidPercentAndUnicodeDoNotReencodeExistingEscapes() throws {
        let input = "https://example.com/א%name%2Fב?value=%25&plain=100%"
        let expected = "https://example.com/%D7%90%25name%2F%D7%91?value=%25&plain=100%25"
        let parsed = try XCTUnwrap(AnytypeURL(string: input))
        let saved = AnytypeURL(url: parsed.url).absoluteString
        let restored = try XCTUnwrap(AnytypeURL(string: saved))

        XCTAssertEqual(parsed.absoluteString, input)
        XCTAssertEqual(parsed.url.absoluteString, expected)
        XCTAssertEqual(restored.url.absoluteString, expected)
    }

    func testOriginalBrowserInputsKeepCanonicalTargetsThroughSaveEditAndRead() throws {
        let fixtures: [(input: String, canonical: String)] = [
            ("https://www.figma.com/file/zXl9RNoINX07RXg2qZtfKP/Mobile-–-WebClipper-%26-Bookmarks?node-id=12395%3A1153", "https://www.figma.com/file/zXl9RNoINX07RXg2qZtfKP/Mobile-%E2%80%93-WebClipper-%26-Bookmarks?node-id=12395%3A1153"),
            ("https://aliexpress.ru/item/1005001632872336.html?pdp_ext_f=%7B%22ship_from%22%3A%22RU%22%2C%22sku_id%22%3A%2212000019661167164%22%7D&pdp_npi=2%40dis%21RUB%2115%C2%A0444%2C15%20руб.%2110%C2%A0810%2C91%20руб.%21%21%21%21%21%4021135c3a16612697582432384ede90%2112000019661167164%21gdf&sku_id=12000019661167167&spm=a2g0o.tm800090009.9265972970.1.670a1fa2bYJ3bO", "https://aliexpress.ru/item/1005001632872336.html?pdp_ext_f=%7B%22ship_from%22%3A%22RU%22%2C%22sku_id%22%3A%2212000019661167164%22%7D&pdp_npi=2%40dis%21RUB%2115%C2%A0444%2C15%20%D1%80%D1%83%D0%B1.%2110%C2%A0810%2C91%20%D1%80%D1%83%D0%B1.%21%21%21%21%21%4021135c3a16612697582432384ede90%2112000019661167164%21gdf&sku_id=12000019661167167&spm=a2g0o.tm800090009.9265972970.1.670a1fa2bYJ3bO")
        ]
        for fixture in fixtures {
            let parsed = try XCTUnwrap(AnytypeURL(string: fixture.input))
            let saved = AnytypeURL(url: parsed.url).absoluteString
            let restored = try XCTUnwrap(AnytypeURL(string: saved))

            XCTAssertEqual(parsed.absoluteString, fixture.input)
            XCTAssertEqual(parsed.url.absoluteString, fixture.canonical)
            XCTAssertEqual(restored.url.absoluteString, fixture.canonical)
            XCTAssertEqual(restored.url, parsed.url)
        }
    }
}
