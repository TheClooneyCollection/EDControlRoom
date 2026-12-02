from __future__ import annotations

import unittest

from edcr.timing import TimingChannelConfig, TimingConfig, TimingSampler


def _config(*, enabled: bool = True) -> TimingConfig:
    channel = TimingChannelConfig(
        sigma=0.2, min_factor=0.8, max_factor=1.3, min_seconds=0.02
    )
    return TimingConfig(
        enabled=enabled,
        distribution="log_normal",
        delay=channel,
        hold=channel,
        typing=channel,
    )


class TimingSamplerTests(unittest.TestCase):
    def test_disabled_sampler_returns_original_values(self) -> None:
        sampler = TimingSampler(_config(enabled=False))

        self.assertEqual(sampler.sample_delay(0.5), 0.5)
        self.assertEqual(sampler.sample_hold(0.1), 0.1)
        self.assertEqual(sampler.sample_typing_delay(0.05), 0.05)

    def test_sampler_clamps_lognormal_multiplier(self) -> None:
        sampler = TimingSampler(_config(), normal_sampler=lambda mu, sigma: 10.0)

        self.assertEqual(sampler.sample_delay(1.0), 1.3)

    def test_sampler_respects_minimum_seconds(self) -> None:
        sampler = TimingSampler(_config(), normal_sampler=lambda mu, sigma: -10.0)

        self.assertEqual(sampler.sample_hold(0.01), 0.02)

    def test_legacy_factors_cannot_shorten_any_channel(self) -> None:
        for minimum, maximum in ((0.65, 1.75), (0.8, 0.9), (1.1, 1.3)):
            channel = TimingChannelConfig(
                sigma=0.2, min_factor=minimum, max_factor=maximum, min_seconds=0.02
            )
            sampler = TimingSampler(
                TimingConfig(
                    enabled=True,
                    distribution="log_normal",
                    delay=channel,
                    hold=channel,
                    typing=channel,
                ),
                normal_sampler=lambda mu, sigma: -10.0,
            )
            for sample in (
                sampler.sample_delay,
                sampler.sample_hold,
                sampler.sample_typing_delay,
            ):
                for seconds in (0.01, 0.1, 3.0):
                    with self.subTest(
                        minimum=minimum,
                        maximum=maximum,
                        channel=sample.__name__,
                        seconds=seconds,
                    ):
                        self.assertAlmostEqual(
                            sample(seconds), max(0.02, seconds * max(1.0, minimum))
                        )
                self.assertEqual(sample(0.0), 0.0)
                self.assertEqual(sample(-0.1), 0.0)

    def test_repeated_navigation_waits_keep_the_configured_minimum(self) -> None:
        waits: list[float] = []
        sampler = TimingSampler(_config(), normal_sampler=lambda mu, sigma: -10.0)
        sleep = sampler.make_sleep_sleeper(waits.append)

        for _ in range(36):
            sleep(0.1)

        self.assertEqual(waits, [0.1] * 36)

    def test_sleep_sleeper_uses_sampled_delay(self) -> None:
        calls: list[float] = []
        sampler = TimingSampler(_config(), normal_sampler=lambda mu, sigma: 0.0)

        sampler.make_sleep_sleeper(calls.append)(0.5)

        self.assertEqual(calls, [0.5])
