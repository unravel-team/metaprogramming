(ns build
  (:refer-clojure :exclude [test])
  (:require [clojure.java.io :as io]
            [clojure.java.shell :as shell]
            [clojure.string :as str]
            [clojure.tools.build.api :as b]))

(def lib 'unravel.metaprogramming/clojure-scaffold)
(def class-dir "target/classes")
(def basis (delay (b/create-basis {:project "deps.edn"})))

(defn- read-base
  []
  (let [value (str/trim (slurp "resources/VERSION"))]
    (when-not (re-matches #"(0|[1-9]\d*)\.(0|[1-9]\d*)" value)
      (throw (ex-info "VERSION must contain major.minor only" {:value value})))
    value))

(defn- read-version
  ([] (read-version false))
  ([required?]
   (let [base (read-base)
         count (try
                 (let [shallow
                         (shell/sh "git" "rev-parse" "--is-shallow-repository")
                       result (shell/sh "git" "rev-list" "--count" "HEAD")]
                   (when (and (zero? (:exit shallow))
                              (= "false" (str/trim (:out shallow)))
                              (zero? (:exit result))
                              (re-matches #"[1-9]\d*" (str/trim (:out result))))
                     (str/trim (:out result))))
                 (catch java.io.IOException _ nil))]
     (if count
       (str base "." count)
       (let
         [message
            "Version patch unknown: full Git history and a committed HEAD are required."]
         (if required?
           (throw (ex-info message {}))
           (do (binding [*out* *err*] (println message))
               (str base ".0-unknown"))))))))

(defn version [_] (println (read-version)))

(defn build-version [_] (println (read-version true)))

(defn- bump-version!
  [component]
  (let [[major minor] (mapv bigint (str/split (read-base) #"\."))
        bumped (case component
                 :major [(inc major) 0]
                 :minor [major (inc minor)])
        value (str/join "." bumped)]
    (spit "resources/VERSION" (str value "\n"))
    (println value)))

(defn major [_] (bump-version! :major))

(defn minor [_] (bump-version! :minor))

(defn jar-file [] (format "target/%s-%s.jar" (name lib) (read-version)))

(defn pom-file
  []
  (format "target/classes/META-INF/maven/%s/%s/pom.xml"
          (namespace lib)
          (name lib)))

(defn library-name [_] (println lib))

(defn artifact-path [_] (println (jar-file)))

(defn pom-path [_] (println (pom-file)))

(defn- run-command!
  [command-args]
  (println (str "Running: " (str/join " " command-args)))
  (let [{:keys [exit], :as result} (b/process {:command-args command-args})]
    (when-not (zero? exit)
      (throw (ex-info (str "Command failed: " (str/join " " command-args))
                      result)))))

(defn- clojure! [& args] (run-command! (into ["clojure" "-Srepro"] args)))

(defn clean [_] (b/delete {:path "target"}))

(defn test [_] (clojure! "-M:test"))

(defn test-llm [_] (clojure! "-M:test" "-i" ":llm"))

(defn test-integration [_] (clojure! "-M:test" "-i" ":integration"))

(defn jar
  [_]
  (clean nil)
  (b/copy-dir {:src-dirs ["src" "app" "resources"], :target-dir class-dir})
  (io/copy (io/file "LICENSE") (io/file class-dir "LICENSE"))
  (let [resource (io/file class-dir "metaprogramming/version.txt")]
    (io/make-parents resource)
    (spit resource (str (read-version) "\n")))
  (b/write-pom {:class-dir class-dir,
                :lib lib,
                :version (read-version),
                :basis @basis,
                :src-dirs ["src"]})
  (b/jar {:class-dir class-dir, :jar-file (jar-file)})
  (println (str "Created " (jar-file))))

(defn install
  [_]
  (jar nil)
  (b/install {:basis @basis,
              :lib lib,
              :version (read-version),
              :jar-file (jar-file),
              :class-dir class-dir})
  (println (format "Installed %s %s locally" lib (read-version))))

(defn deploy [_] (run-command! ["make" "deploy-clojars"]))
