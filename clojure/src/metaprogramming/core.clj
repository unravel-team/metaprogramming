(ns metaprogramming.core
  (:require [clojure.java.io :as io]
            [clojure.string :as str]))

(defn version
  "Return the embedded build version; direct source runs never guess a patch."
  []
  (if-let [built (io/resource "metaprogramming/version.txt")]
    (str/trim (slurp built))
    (str (str/trim (slurp (io/resource "VERSION"))) ".0-unknown")))

(defn example "Example function." [x] (* x 2))
