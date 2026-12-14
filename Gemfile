ruby File.read(File.join(__dir__, '.ruby-version')).strip

source 'https://rubygems.org'

gem 'fastlane', '~> 2.243.0'
gem 'fastlane-plugin-sentry', '1.15.0'
gem 'license_finder', '~> 7.2.3'
# Keep the patched rubyzip floor explicit for both tooling consumers.
gem 'rubyzip', '>= 3.4.0', '< 4.0'
# https://github.com/CocoaPods/Xcodeproj/pull/942
# branch - "feature/Xcode-16.0-Support"
gem 'xcodeproj', git: "https://github.com/Brett-Best/Xcodeproj", ref: "2b87c2c" 

plugins_path = File.join(File.dirname(__FILE__), 'fastlane', 'Pluginfile')
eval_gemfile(plugins_path) if File.exist?(plugins_path)
