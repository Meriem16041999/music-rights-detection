import {
  useEffect,
  useRef,
  useState,
} from "react";

import WaveSurfer from "wavesurfer.js";

const API = "http://127.0.0.1:8000";

function formatTime(seconds) {
  const value = Math.max(
    0,
    Math.floor(Number(seconds) || 0)
  );

  const hh = String(
    Math.floor(value / 3600)
  ).padStart(2, "0");

  const mm = String(
    Math.floor((value % 3600) / 60)
  ).padStart(2, "0");

  const ss = String(
    value % 60
  ).padStart(2, "0");

  return `${hh}:${mm}:${ss}`;
}

export default function ReferenceCompare({
  row,
  episodeUrl,
  onApplyTiming,
}) {
  const episodeContainer = useRef(null);
  const referenceContainer = useRef(null);

  const episodeWave = useRef(null);
  const referenceWave = useRef(null);

  const [references, setReferences] = useState([]);
  const [referenceId, setReferenceId] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [timeIn, setTimeIn] = useState(0);
  const [timeOut, setTimeOut] = useState(0);

  const [episodePosition, setEpisodePosition] =
    useState(0);

  const [referencePosition, setReferencePosition] =
    useState(0);

  // Charger les références une seule fois
  useEffect(() => {
    let active = true;

    fetch(`${API}/juste-prix/references`)
      .then((response) => {
        if (!response.ok) {
          throw new Error(
            "Impossible de charger les références"
          );
        }

        return response.json();
      })
      .then((data) => {
        if (active) {
          setReferences(
            data.references || []
          );
        }
      })
      .catch((err) => {
        if (active) {
          setError(err.message);
        }
      });

    return () => {
      active = false;
    };
  }, []);

  // Initialiser les timecodes du bloc sélectionné
  useEffect(() => {
    if (!row) return;

    setTimeIn(
      Number(row.start_sec) || 0
    );

    setTimeOut(
      Number(row.end_sec) || 0
    );
  }, [row]);

  // Proposer la référence dont le nom
  // correspond le mieux au titre
  useEffect(() => {
    if (!row || references.length === 0) {
      return;
    }

    let active = true;

    const params = new URLSearchParams({
      title: row.title || "",
    });

    fetch(
      `${API}/juste-prix/references?${params}`
    )
      .then((response) => response.json())
      .then((data) => {
        if (!active) return;

        const best = data.candidates?.[0];

        if (
          best &&
          best.match_score >= 0.65
        ) {
          setReferenceId(best.id);
        } else {
          setReferenceId("");
        }
      })
      .catch(() => {
        if (active) {
          setReferenceId("");
        }
      });

    return () => {
      active = false;
    };
  }, [row?.title, references]);

  // Lecteur émission
  useEffect(() => {
    if (
      !episodeContainer.current ||
      !episodeUrl
    ) {
      return;
    }

    const wave = WaveSurfer.create({
      container: episodeContainer.current,
      waveColor: "#75A9D6",
      progressColor: "#2563EB",
      cursorColor: "#111827",
      height: 90,
      normalize: true,
      url: episodeUrl,
    });

    episodeWave.current = wave;

    const onTime = (time) => {
      setEpisodePosition(time);
    };

    wave.on("timeupdate", onTime);

    return () => {
      episodeWave.current = null;
      wave.destroy();
    };
  }, [episodeUrl]);

  // Lecteur référence
  useEffect(() => {
    if (
      !referenceContainer.current ||
      !referenceId
    ) {
      return;
    }

    const url =
      `${API}/juste-prix/reference-audio?` +
      new URLSearchParams({
        reference_id: referenceId,
      });

    const wave = WaveSurfer.create({
      container: referenceContainer.current,
      waveColor: "#73C7AD",
      progressColor: "#0F8B68",
      cursorColor: "#111827",
      height: 90,
      normalize: true,
      url,
    });

    referenceWave.current = wave;

    wave.on("timeupdate", (time) => {
      setReferencePosition(time);
    });

    return () => {
      referenceWave.current = null;
      wave.destroy();
    };
  }, [referenceId]);

  const seekEpisode = () => {
    const wave = episodeWave.current;

    if (!wave) return;

    const duration = wave.getDuration();

    if (!duration) return;

    wave.setTime(
      Math.min(timeIn, duration)
    );
  };

  const markIn = () => {
    setTimeIn(episodePosition);
  };

  const markOut = () => {
    setTimeOut(episodePosition);
  };

  const apply = () => {
    if (!row) return;

    if (timeOut <= timeIn) {
      setError(
        "Le Time Out doit être après le Time In."
      );
      return;
    }

    setError("");

    onApplyTiming?.({
      ...row,
      start_sec: timeIn,
      end_sec: timeOut,
      time_in: formatTime(timeIn),
      time_out: formatTime(timeOut),
      duration: formatTime(
        timeOut - timeIn
      ),
      timing_source: "MANUAL",
    });
  };

  if (!row) {
    return (
      <div className="reference-compare">
        Sélectionne un bloc sur la timeline.
      </div>
    );
  }

  return (
    <div className="reference-compare">
      <h3>Comparaison audio — {row.title}</h3>

      <div className="reference-compare-grid">
        <section>
          <h4>Audio émission</h4>

          <div ref={episodeContainer} />

          <p>
            Position : {formatTime(episodePosition)}
          </p>

          <button
            type="button"
            onClick={() =>
              episodeWave.current?.playPause()
            }
          >
            Lecture / Pause
          </button>

          <button
            type="button"
            onClick={seekEpisode}
          >
            Aller au Time In
          </button>

          <button
            type="button"
            onClick={markIn}
          >
            Marquer IN
          </button>

          <button
            type="button"
            onClick={markOut}
          >
            Marquer OUT
          </button>
        </section>

        <section>
          <h4>Audio de référence</h4>

          <select
            value={referenceId}
            onChange={(event) =>
              setReferenceId(
                event.target.value
              )
            }
          >
            <option value="">
              Choisir une référence
            </option>

            {references.map((ref) => (
              <option
                key={ref.id}
                value={ref.id}
              >
                {ref.title}
              </option>
            ))}
          </select>

          <div ref={referenceContainer} />

          <p>
            Position : {formatTime(referencePosition)}
          </p>

          <button
            type="button"
            disabled={!referenceId}
            onClick={() =>
              referenceWave.current?.playPause()
            }
          >
            Lecture / Pause
          </button>
        </section>
      </div>

      <div className="reference-compare-timing">
        <label>
          Time In (secondes)
          <input
            type="number"
            step="0.01"
            value={timeIn}
            onChange={(event) =>
              setTimeIn(
                Number(event.target.value)
              )
            }
          />
        </label>

        <label>
          Time Out (secondes)
          <input
            type="number"
            step="0.01"
            value={timeOut}
            onChange={(event) =>
              setTimeOut(
                Number(event.target.value)
              )
            }
          />
        </label>

        <p>
          Durée : {formatTime(timeOut - timeIn)}
        </p>

        <button
          type="button"
          onClick={apply}
        >
          Appliquer les timecodes
        </button>
      </div>

      {loading && <p>Chargement...</p>}
      {error && <p role="alert">{error}</p>}
    </div>
  );
}