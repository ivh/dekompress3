#include <nanobind/nanobind.h>
#include <nanobind/ndarray.h>
#include <nanobind/stl/string.h>
#include <nanobind/stl/vector.h>
#include <vector>
#include <string>
#include <memory>
#include <cstring>
#include <algorithm>

// Include the original C decompression code
extern "C" {
    // Forward declarations from unkompress3.c
    int ukopen_(int *ifile, char *file_data, char *file_descr);
    int ukclose_(int *ifile);
    int ukread_(int *ifile, double *ptwave1, double *ptwave2,
                double *wl, int *element,
                float *j_low, double *e_low, float *j_high, double *e_high,
                float *loggf, float *gamrad, float *gamst,
                float *gamvw, float *lande_low, float *lande_high,
                char *str);
}

namespace nb = nanobind;
using namespace nb::literals;

class VALD3Reader {
private:
    int file_handle;
    bool is_open;
    std::string data_file;
    std::string desc_file;

public:
    VALD3Reader(const char* data_filename, const char* desc_filename)
        : file_handle(1), is_open(false), data_file(data_filename), desc_file(desc_filename) {
        open();
    }

    ~VALD3Reader() {
        close();
    }

    void open() {
        if (is_open) return;

        // Prepare filenames as expected by ukopen_ (with trailing spaces)
        std::string data_with_space = data_file + " ";
        std::string desc_with_space = desc_file + " ";

        // Convert to char arrays for C interface
        std::vector<char> data_buf(data_with_space.size() + 1);
        std::vector<char> desc_buf(desc_with_space.size() + 1);

        strcpy(data_buf.data(), data_with_space.c_str());
        strcpy(desc_buf.data(), desc_with_space.c_str());

        int result = ukopen_(&file_handle, data_buf.data(), desc_buf.data());
        if (result < 0) {
            throw std::runtime_error("Failed to open VALD3 files. Error code: " + std::to_string(result));
        }
        is_open = true;
    }

    void close() {
        if (is_open) {
            ukclose_(&file_handle);
            is_open = false;
        }
    }

    int test_simple() {
        return 42;  // Simple test function
    }

    nb::dict query_range(double wl_min, double wl_max, int max_lines = 100000) {
        if (!is_open) {
            throw std::runtime_error("VALD3 file not open");
        }

        if (wl_min >= wl_max) {
            throw std::runtime_error("Invalid wavelength range");
        }

        // Use array size up to max_lines
        const int ARRAY_SIZE = std::min(max_lines, 100000);
        std::vector<double> wl(ARRAY_SIZE);
        std::vector<int> element(ARRAY_SIZE);
        std::vector<float> j_low(ARRAY_SIZE), j_high(ARRAY_SIZE);
        std::vector<double> e_low(ARRAY_SIZE), e_high(ARRAY_SIZE);
        std::vector<float> loggf(ARRAY_SIZE);
        std::vector<float> gamrad(ARRAY_SIZE), gamst(ARRAY_SIZE), gamvw(ARRAY_SIZE);
        std::vector<float> lande_low(ARRAY_SIZE), lande_high(ARRAY_SIZE);
        std::vector<char> str(ARRAY_SIZE * 210);  // 210 bytes per line for string data

        // Call the C function with proper parameters
        int nlines = ukread_(&file_handle, &wl_min, &wl_max,
                            wl.data(), element.data(),
                            j_low.data(), e_low.data(), j_high.data(), e_high.data(),
                            loggf.data(), gamrad.data(), gamst.data(), gamvw.data(),
                            lande_low.data(), lande_high.data(),
                            str.data());

        if (nlines < 0) {
            throw std::runtime_error("Error reading VALD3 data. Error code: " + std::to_string(nlines));
        }

        // Clamp nlines to array size
        nlines = std::min(nlines, ARRAY_SIZE);

        // Create Python dict to return
        nb::dict result;
        result["nlines"] = nlines;

        if (nlines > 0) {
            // Create numpy arrays and copy data
            size_t shape[1] = {static_cast<size_t>(nlines)};

            // Wavelength (double)
            auto wl_array = nb::ndarray<nb::numpy, double, nb::shape<-1>>(
                wl.data(), 1, shape);
            result["wavelength_vacuum"] = wl_array;

            // Species code (int32)
            auto species_array = nb::ndarray<nb::numpy, int, nb::shape<-1>>(
                element.data(), 1, shape);
            result["species_code"] = species_array;

            // log(gf) (float32)
            auto loggf_array = nb::ndarray<nb::numpy, float, nb::shape<-1>>(
                loggf.data(), 1, shape);
            result["loggf"] = loggf_array;

            // Energy levels (double)
            auto e_lower_array = nb::ndarray<nb::numpy, double, nb::shape<-1>>(
                e_low.data(), 1, shape);
            result["e_lower"] = e_lower_array;

            auto e_upper_array = nb::ndarray<nb::numpy, double, nb::shape<-1>>(
                e_high.data(), 1, shape);
            result["e_upper"] = e_upper_array;

            // J quantum numbers (float32)
            auto j_lower_array = nb::ndarray<nb::numpy, float, nb::shape<-1>>(
                j_low.data(), 1, shape);
            result["j_lower"] = j_lower_array;

            auto j_upper_array = nb::ndarray<nb::numpy, float, nb::shape<-1>>(
                j_high.data(), 1, shape);
            result["j_upper"] = j_upper_array;

            // Landé g-factors (float32)
            auto lande_lower_array = nb::ndarray<nb::numpy, float, nb::shape<-1>>(
                lande_low.data(), 1, shape);
            result["lande_lower"] = lande_lower_array;

            auto lande_upper_array = nb::ndarray<nb::numpy, float, nb::shape<-1>>(
                lande_high.data(), 1, shape);
            result["lande_upper"] = lande_upper_array;

            // Damping constants (float32)
            auto gamma_rad_array = nb::ndarray<nb::numpy, float, nb::shape<-1>>(
                gamrad.data(), 1, shape);
            result["gamma_rad"] = gamma_rad_array;

            auto gamma_stark_array = nb::ndarray<nb::numpy, float, nb::shape<-1>>(
                gamst.data(), 1, shape);
            result["gamma_stark"] = gamma_stark_array;

            auto gamma_vdw_array = nb::ndarray<nb::numpy, float, nb::shape<-1>>(
                gamvw.data(), 1, shape);
            result["gamma_vdw"] = gamma_vdw_array;

            // String data (210 bytes per line: term designations, source, etc.)
            // We'll return this as a single byte array for now
            // The Python wrapper can parse it
            size_t str_shape[1] = {static_cast<size_t>(nlines * 210)};
            auto str_array = nb::ndarray<nb::numpy, char, nb::shape<-1>>(
                str.data(), 1, str_shape);
            result["string_data"] = str_array;
        }

        return result;
    }

    bool is_file_open() const {
        return is_open;
    }
};

NB_MODULE(vald3_decompress, m) {
    m.doc() = "VALD3 decompression wrapper using nanobind";

    nb::class_<VALD3Reader>(m, "VALD3Reader")
        .def(nb::init<const char*, const char*>(),
             "data_file"_a, "desc_file"_a,
             "Initialize VALD3Reader with compressed data and descriptor files")
        .def("test_simple", &VALD3Reader::test_simple,
             "Simple test function")
        .def("query_range", &VALD3Reader::query_range,
             "wl_min"_a, "wl_max"_a, "max_lines"_a = 100000,
             "Query spectral lines in wavelength range [wl_min, wl_max] - returns dict with arrays")
        .def("is_open", &VALD3Reader::is_file_open,
             "Check if the VALD3 file is open")
        .def("close", &VALD3Reader::close,
             "Close the VALD3 file");
}