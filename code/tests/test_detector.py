from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


@unittest.skipUnless(all(find_spec(name) for name in ("torch", "torchvision", "PIL")), "detector extras required")
class DetectorTests(unittest.TestCase):
    def test_native_image_emitter_and_one_optimizer_update(self):
        from PIL import Image
        import torch

        from midog_ce import adaptation, crops, detector, inference

        torch.manual_seed(42)
        torch.set_num_threads(2)
        model = detector.MicroscopyRetinaNet().eval()
        anchors = detector.reference_anchors()
        stats = {"mean": [.5, .5, .5], "std": [.25, .25, .25]}
        self.assertEqual(tuple(anchors.shape), (5120, 4))
        with TemporaryDirectory() as folder:
            image = Path(folder) / "invented.png"
            Image.new("RGB", (512, 512), (170, 110, 155)).save(image)
            paths = {image.name: image}
            source = crops.Crops({image.name: [(240, 240, 268, 268)]}, paths, stats, repeats=1, physical_batch=1)
            first = source.batch_at(0)
            self.assertEqual(first[2], source.batch_at(0)[2])
            emitted = inference.export_roi(model, image, [.25, .5], stats, "cpu", anchors, mode="harmonized")
            self.assertEqual(emitted["dimensions"], [512, 512])
            self.assertEqual(emitted["tile_count"], 1)
            self.assertFalse(emitted["labels_read"])
            self.assertEqual(emitted["raw_predictions"], [])
            boxes = torch.tensor([[235., 235., 261., 261.]])
            masks, gt = adaptation.target_assignment(anchors, boxes)
            self.assertTrue(bool((masks >= 0).any()))
            self.assertTrue(bool((masks == -2).any()))

            class TargetBatch:
                def batch_at(self, cursor):
                    return first[0], [(masks, gt)], "invented-target"

            optimizer = detector.make_optimizer(model)
            old = model.classifier[-1].bias.detach().clone()
            observed = adaptation.forward_update(model, optimizer, source, TargetBatch(), anchors, 0, 500, "cpu")
            self.assertEqual(observed["update"], 1)
            self.assertEqual(observed["source_fingerprints"], first[2])
            self.assertEqual(observed["target_schedule_sha256"], "invented-target")
            self.assertGreater(observed["gradient_norm"], 0)
            self.assertFalse(torch.equal(old, model.classifier[-1].bias))
            duplicate_boxes = torch.tensor([[0., 0., 20., 20.], [1., 1., 21., 21.], [40., 40., 60., 60.]])
            self.assertEqual(inference.box_nms_frozen_order(duplicate_boxes, torch.tensor([.8, .8, .6])).tolist(), [0, 2])
            self.assertEqual(inference.tile_origins(972, 512, "harmonized"), [(0, 0), (460, 0)])


if __name__ == "__main__":
    unittest.main()
