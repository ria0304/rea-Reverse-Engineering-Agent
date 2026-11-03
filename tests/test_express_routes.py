from rea.structural.routes import analyze_express_routes


def create_project(tmp_path):
    backend = tmp_path / "Backend"
    routes = backend / "Routes"
    routes.mkdir(parents=True)

    (backend / "index.js").write_text("""
import express from 'express';
import pinRouter from './Routes/pin.route.js';

const app = express();
app.use('/pins', pinRouter);
""")

    (routes / "pin.route.js").write_text("""
import express from 'express';
import { getPins, createPin } from '../Controller/pin.controller.js';
import { verifyToken } from '../Middlewares/verifyToken.js';

const router = express.Router();

router.get('/', getPins);
router.post('/', verifyToken, createPin);

export default router;
""")

    return tmp_path


def test_extracts_route_count_and_mount(tmp_path):
    project = create_project(tmp_path)

    result = analyze_express_routes(project)

    assert result["total_routes"] == 2
    assert result["router_mounts"] == {"pinRouter": "/pins"}


def test_extracts_full_paths_and_methods(tmp_path):
    project = create_project(tmp_path)

    result = analyze_express_routes(project)
    routes = result["routes"]

    assert routes[0]["method"] == "GET"
    assert routes[0]["full_path"] == "/pins/"

    assert routes[1]["method"] == "POST"
    assert routes[1]["full_path"] == "/pins/"


def test_identifies_middleware_and_controller(tmp_path):
    project = create_project(tmp_path)

    result = analyze_express_routes(project)
    routes = result["routes"]

    assert routes[0]["middleware"] == []
    assert routes[0]["controllers"] == ["getPins"]

    assert routes[1]["middleware"] == ["verifyToken"]
    assert routes[1]["controllers"] == ["createPin"]


def test_preserves_source_evidence(tmp_path):
    project = create_project(tmp_path)

    result = analyze_express_routes(project)

    for route in result["routes"]:
        assert route["file"] == "Backend/Routes/pin.route.js"
        assert route["line"] > 0
