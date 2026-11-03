from rea.parsers.javascript import parse_javascript


def test_extracts_functions_and_classes():
    source = """
export function getUser() {
    return true;
}

class UserService {
    findUser() {
        return null;
    }
}
"""
    result = parse_javascript(source, "sample.js")

    assert any(
        item["name"] == "getUser" and item["exported"]
        for item in result["functions"]
    )
    assert any(item["name"] == "UserService" for item in result["classes"])
    assert result["classes"][0]["methods"][0]["name"] == "findUser"


def test_detects_react_component_and_hooks():
    source = """
import React, { useState } from "react";

export const PinCard = () => {
    const [liked, setLiked] = useState(false);
    return <div>{liked ? "Liked" : "Like"}</div>;
};
"""
    result = parse_javascript(source, "PinCard.jsx")

    assert len(result["components"]) == 1
    assert result["components"][0]["name"] == "PinCard"
    assert result["components"][0]["hooks"][0]["name"] == "useState"


def test_detects_syntax_errors():
    result = parse_javascript("function broken( {", "broken.js")

    assert result["summary"]["syntax_error_count"] > 0
