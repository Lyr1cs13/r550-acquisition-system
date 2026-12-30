window.R550_EXAMPLES = {
  "cancel": {
    "steps": [
      {
        "accepted": 0,
        "events": 0,
        "last": null,
        "missing": 0,
        "phase": "new",
        "rejected": 0
      },
      {
        "accepted": 0,
        "events": 1,
        "last": "start",
        "missing": 0,
        "phase": "active",
        "rejected": 0
      },
      {
        "accepted": 1,
        "events": 2,
        "last": "accept",
        "missing": 0,
        "phase": "active",
        "rejected": 0
      },
      {
        "accepted": 1,
        "events": 3,
        "last": "cancel",
        "missing": 0,
        "phase": "cancelled",
        "rejected": 0
      }
    ],
    "trace": "{\"schema\":\"r550.events/1\"}\n{\"event\":\"start\",\"seq\":1}\n{\"event\":\"accept\",\"seq\":2}\n{\"event\":\"cancel\",\"seq\":3}\n{\"count\":3,\"sha256\":\"998a362357f609dd58cd6832a4f58247a7865065764070a49e708281cb4d6a06\"}\n"
  },
  "complete": {
    "steps": [
      {
        "accepted": 0,
        "events": 0,
        "last": null,
        "missing": 0,
        "phase": "new",
        "rejected": 0
      },
      {
        "accepted": 0,
        "events": 1,
        "last": "start",
        "missing": 0,
        "phase": "active",
        "rejected": 0
      },
      {
        "accepted": 1,
        "events": 2,
        "last": "accept",
        "missing": 0,
        "phase": "active",
        "rejected": 0
      },
      {
        "accepted": 1,
        "events": 3,
        "last": "gap",
        "missing": 1,
        "phase": "active",
        "rejected": 0
      },
      {
        "accepted": 1,
        "events": 4,
        "last": "reject",
        "missing": 1,
        "phase": "active",
        "rejected": 1
      },
      {
        "accepted": 1,
        "events": 5,
        "last": "end",
        "missing": 1,
        "phase": "complete",
        "rejected": 1
      }
    ],
    "trace": "{\"schema\":\"r550.events/1\"}\n{\"event\":\"start\",\"seq\":1}\n{\"event\":\"accept\",\"seq\":2}\n{\"event\":\"gap\",\"seq\":3}\n{\"event\":\"reject\",\"seq\":4}\n{\"event\":\"end\",\"seq\":5}\n{\"count\":5,\"sha256\":\"124de3dc8794684fa33f9e57b1d0a97bb3c367e52d5bde1815cd7a5c994f1df2\"}\n"
  },
  "fault": {
    "steps": [
      {
        "accepted": 0,
        "events": 0,
        "last": null,
        "missing": 0,
        "phase": "new",
        "rejected": 0
      },
      {
        "accepted": 0,
        "events": 1,
        "last": "start",
        "missing": 0,
        "phase": "active",
        "rejected": 0
      },
      {
        "accepted": 1,
        "events": 2,
        "last": "accept",
        "missing": 0,
        "phase": "active",
        "rejected": 0
      },
      {
        "accepted": 1,
        "events": 3,
        "last": "gap",
        "missing": 1,
        "phase": "active",
        "rejected": 0
      },
      {
        "accepted": 1,
        "events": 4,
        "last": "fail",
        "missing": 1,
        "phase": "failed",
        "rejected": 0
      }
    ],
    "trace": "{\"schema\":\"r550.events/1\"}\n{\"event\":\"start\",\"seq\":1}\n{\"event\":\"accept\",\"seq\":2}\n{\"event\":\"gap\",\"seq\":3}\n{\"event\":\"fail\",\"seq\":4}\n{\"count\":4,\"sha256\":\"ca64852e6e4427eb2adc071d21ab592ab5b877282bf014933884e66f7c898789\"}\n"
  },
  "pause": {
    "steps": [
      {
        "accepted": 0,
        "events": 0,
        "last": null,
        "missing": 0,
        "phase": "new",
        "rejected": 0
      },
      {
        "accepted": 0,
        "events": 1,
        "last": "start",
        "missing": 0,
        "phase": "active",
        "rejected": 0
      },
      {
        "accepted": 1,
        "events": 2,
        "last": "accept",
        "missing": 0,
        "phase": "active",
        "rejected": 0
      },
      {
        "accepted": 1,
        "events": 3,
        "last": "uncertain",
        "missing": 0,
        "phase": "paused",
        "rejected": 0
      },
      {
        "accepted": 1,
        "events": 4,
        "last": "resume",
        "missing": 0,
        "phase": "active",
        "rejected": 0
      },
      {
        "accepted": 1,
        "events": 5,
        "last": "gap",
        "missing": 1,
        "phase": "active",
        "rejected": 0
      },
      {
        "accepted": 1,
        "events": 6,
        "last": "reject",
        "missing": 1,
        "phase": "active",
        "rejected": 1
      },
      {
        "accepted": 1,
        "events": 7,
        "last": "end",
        "missing": 1,
        "phase": "complete",
        "rejected": 1
      }
    ],
    "trace": "{\"schema\":\"r550.events/1\"}\n{\"event\":\"start\",\"seq\":1}\n{\"event\":\"accept\",\"seq\":2}\n{\"event\":\"uncertain\",\"seq\":3}\n{\"event\":\"resume\",\"seq\":4}\n{\"event\":\"gap\",\"seq\":5}\n{\"event\":\"reject\",\"seq\":6}\n{\"event\":\"end\",\"seq\":7}\n{\"count\":7,\"sha256\":\"7d37d5a530a24100d4473b5c041bb52fed34720784ab5061bfa64b8ae223fe01\"}\n"
  }
};
