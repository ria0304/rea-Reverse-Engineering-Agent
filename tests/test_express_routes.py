from rea.structural.routes import analyze_express_routes


def create_project(tmp_path):
    backend = tmp_path / "Backend"
    routes = backend / "Routes"
    routes.mkdir(parents=True)

    controllers = backend / "Controller"
    controllers.mkdir(parents=True)

    (controllers / "pin.controller.js").write_text("""
export const getPins = async (req, res) => {};
export const createPin = async (req, res) => {};
""")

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



def test_resolves_controller_exports_to_source_files(tmp_path):
    project = create_project(tmp_path)

    result = analyze_express_routes(project)
    routes = result["routes"]

    get_route = routes[0]
    post_route = routes[1]

    assert get_route["unresolved_controllers"] == []
    assert post_route["unresolved_controllers"] == []

    get_controller = get_route["resolved_controllers"][0]
    post_controller = post_route["resolved_controllers"][0]

    assert get_controller["handler"] == "getPins"
    assert get_controller["controller_export"] == "getPins"
    assert get_controller["controller_file"] == (
        "Backend/Controller/pin.controller.js"
    )
    assert get_controller["controller_line"] == 2
    assert get_controller["controller_resolved"] is True

    assert post_controller["handler"] == "createPin"
    assert post_controller["controller_export"] == "createPin"
    assert post_controller["controller_file"] == (
        "Backend/Controller/pin.controller.js"
    )
    assert post_controller["controller_line"] == 3
    assert post_controller["controller_resolved"] is True
