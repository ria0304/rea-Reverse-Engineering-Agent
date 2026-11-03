from rea.structural.schemas import extract_mongoose_models


def create_project(tmp_path):
    models = tmp_path / "Backend" / "Models"
    models.mkdir(parents=True)

    (models / "user.model.js").write_text("""
import mongoose, { Schema } from "mongoose";

const userSchema = new Schema({
    name: String,
    email: {
        type: String,
        required: true,
        unique: true,
    },
    tags: {
        type: [String],
    },
    organisation: {
        type: Schema.Types.ObjectId,
        ref: "Organisation",
    },
}, { timestamps: true });

export default mongoose.model("User", userSchema);
""")

    return tmp_path


def test_extracts_model_and_schema_fields(tmp_path):
    result = extract_mongoose_models(create_project(tmp_path))

    assert result["total_models"] == 1

    model = result["models"][0]

    assert model["model"] == "User"
    assert model["schema_variable"] == "userSchema"
    assert model["file"] == "Backend/Models/user.model.js"


def test_extracts_shorthand_and_nested_field_types(tmp_path):
    result = extract_mongoose_models(create_project(tmp_path))
    fields = result["models"][0]["fields"]

    assert fields["name"]["type"] == "String"
    assert fields["email"]["type"] == "String"
    assert fields["email"]["required"] is True
    assert fields["email"]["unique"] is True
    assert fields["tags"]["type"] == "Array[String]"
    assert fields["organisation"]["type"] == "ObjectId"
    assert fields["organisation"]["ref"] == "Organisation"


def test_extracts_schema_options(tmp_path):
    result = extract_mongoose_models(create_project(tmp_path))

    assert result["models"][0]["options"] == {
        "timestamps": True
    }


def test_extracts_source_line_evidence(tmp_path):
    result = extract_mongoose_models(create_project(tmp_path))
    model = result["models"][0]

    assert model["schema_line"] > 0
    assert model["line"] > 0
